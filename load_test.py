#!/usr/bin/env python3
"""
Load Testing Script for API Throttling Verification
Tests rate limiting by sending configurable number of requests to an endpoint
"""

import asyncio
import aiohttp
import argparse
import time
import os
from dataclasses import dataclass, field
from typing import List, Literal
from datetime import datetime
import json
from dotenv import load_dotenv


@dataclass
class RequestResult:
    """Individual request result"""
    request_number: int
    status_code: int
    response_time: float
    timestamp: datetime
    error: str = None
    response_body: str = None
    response_headers: dict = None


@dataclass
class TestResults:
    """Aggregated test results"""
    total_requests: int
    successful_requests: int = 0
    failed_requests: int = 0
    throttled_requests: int = 0
    first_throttle_at: int = None
    total_time: float = 0
    results: List[RequestResult] = field(default_factory=list)

    def add_result(self, result: RequestResult):
        """Add a request result and update counters"""
        self.results.append(result)

        if result.status_code == 200:
            self.successful_requests += 1
        elif result.status_code in [429, 503]:  # Common throttling status codes
            self.throttled_requests += 1
            if self.first_throttle_at is None:
                self.first_throttle_at = result.request_number
        else:
            self.failed_requests += 1

    def print_summary(self):
        """Print test summary"""
        print("\n" + "="*60)
        print("LOAD TEST RESULTS")
        print("="*60)
        print(f"Total requests:      {self.total_requests}")
        print(f"Successful (200):    {self.successful_requests}")
        print(f"Throttled (429/503): {self.throttled_requests}")
        print(f"Failed (other):      {self.failed_requests}")
        print(f"Total time:          {self.total_time:.2f}s")

        if self.first_throttle_at:
            print(f"\n⚠️  First throttle occurred at request #{self.first_throttle_at}")
        else:
            print(f"\n✅ No throttling detected (expected after request 1000)")

        print("="*60)

        # Show last 10 requests for verification
        print("\nLast 10 requests:")
        for result in self.results[-10:]:
            status_icon = "✅" if result.status_code == 200 else "❌"
            print(f"  {status_icon} Request #{result.request_number}: "
                  f"HTTP {result.status_code} ({result.response_time:.3f}s)")

    def save_detailed_report(self, filename: str = "load_test_report.json"):
        """Save detailed report to JSON file"""
        report = {
            "summary": {
                "total_requests": self.total_requests,
                "successful_requests": self.successful_requests,
                "failed_requests": self.failed_requests,
                "throttled_requests": self.throttled_requests,
                "first_throttle_at": self.first_throttle_at,
                "total_time": self.total_time
            },
            "requests": [
                {
                    "number": r.request_number,
                    "status": r.status_code,
                    "time": r.response_time,
                    "timestamp": r.timestamp.isoformat(),
                    "error": r.error,
                    "response": r.response_body,
                    "headers": r.response_headers
                }
                for r in self.results
            ]
        }

        with open(filename, 'w') as f:
            json.dump(report, f, indent=2)

        print(f"\n📄 Detailed report saved to: {filename}")


class LoadTester:
    """Main load testing class"""

    def __init__(self, url: str, total_requests: int, mode: Literal["burst", "distributed", "rafagas"],
                 burst_size: int = 100, burst_delay: float = 5.0, distributed_delay: float = None,
                 headers: dict = None, verify_ssl: bool = False):
        self.url = url
        self.total_requests = total_requests
        self.mode = mode
        self.burst_size = burst_size
        self.burst_delay = burst_delay
        self.distributed_delay = distributed_delay
        self.headers = headers or {"Content-Type": "application/json"}
        self.verify_ssl = verify_ssl
        self.results = TestResults(total_requests=total_requests)

    async def make_request(self, session: aiohttp.ClientSession, request_number: int) -> RequestResult:
        """Make a single HTTP request"""
        start_time = time.time()
        timestamp = datetime.now()

        try:
            async with session.get(self.url, headers=self.headers) as response:
                response_time = time.time() - start_time
                body = await response.text()

                # Capture all response headers
                headers_dict = {k: v for k, v in response.headers.items()}

                return RequestResult(
                    request_number=request_number,
                    status_code=response.status,
                    response_time=response_time,
                    timestamp=timestamp,
                    response_body=body,
                    response_headers=headers_dict
                )
        except Exception as e:
            response_time = time.time() - start_time
            return RequestResult(
                request_number=request_number,
                status_code=0,
                response_time=response_time,
                timestamp=timestamp,
                error=str(e)
            )

    async def run_burst_mode(self):
        """Send all requests as fast as possible"""
        print(f"🚀 Running in BURST mode: sending {self.total_requests} requests as fast as possible\n")

        connector = aiohttp.TCPConnector(ssl=self.verify_ssl)
        async with aiohttp.ClientSession(connector=connector) as session:
            tasks = [
                self.make_request(session, i + 1)
                for i in range(self.total_requests)
            ]

            start_time = time.time()
            results = await asyncio.gather(*tasks)
            self.results.total_time = time.time() - start_time

            for result in results:
                self.results.add_result(result)
                if result.request_number % 100 == 0:
                    print(f"  Completed {result.request_number}/{self.total_requests} requests...")

    async def run_distributed_mode(self):
        """Distribute requests evenly over 1 hour (or custom delay)"""
        if self.distributed_delay is not None:
            delay_between_requests = self.distributed_delay
            total_duration = delay_between_requests * (self.total_requests - 1)
            print(f"📊 Running in DISTRIBUTED mode: {self.total_requests} requests with custom delay")
            print(f"   Delay between requests: {delay_between_requests:.2f}s (total duration: ~{total_duration:.1f}s)\n")
        else:
            delay_between_requests = 3600 / self.total_requests  # 1 hour = 3600 seconds
            print(f"📊 Running in DISTRIBUTED mode: {self.total_requests} requests over 1 hour")
            print(f"   Delay between requests: {delay_between_requests:.2f}s\n")

        connector = aiohttp.TCPConnector(ssl=self.verify_ssl)
        async with aiohttp.ClientSession(connector=connector) as session:
            start_time = time.time()

            for i in range(self.total_requests):
                result = await self.make_request(session, i + 1)
                self.results.add_result(result)

                # Print debug info for each request
                is_html = result.response_body and result.response_body.strip().startswith("<!doctype")
                response_type = "HTML" if is_html else "JSON"
                status_icon = "❌" if is_html else "✅"

                print(f"  {status_icon} Request #{i + 1}: HTTP {result.status_code} ({response_type}, {result.response_time:.3f}s)")

                # Show headers if we got unexpected HTML
                if is_html and result.response_headers:
                    location = result.response_headers.get('Location', 'N/A')
                    content_type = result.response_headers.get('Content-Type', 'N/A')
                    print(f"      ⚠️  Location: {location}, Content-Type: {content_type}")

                # Don't delay after the last request
                if i < self.total_requests - 1:
                    await asyncio.sleep(delay_between_requests)

            self.results.total_time = time.time() - start_time

    async def run_rafagas_mode(self):
        """Send requests in bursts with delays between bursts"""
        num_bursts = (self.total_requests + self.burst_size - 1) // self.burst_size
        print(f"💥 Running in RAFAGAS mode: {num_bursts} bursts of {self.burst_size} requests")
        print(f"   Delay between bursts: {self.burst_delay}s\n")

        connector = aiohttp.TCPConnector(ssl=self.verify_ssl)
        async with aiohttp.ClientSession(connector=connector) as session:
            start_time = time.time()
            request_counter = 0

            for burst_num in range(num_bursts):
                # Calculate how many requests in this burst
                requests_in_burst = min(self.burst_size, self.total_requests - request_counter)

                # Create tasks for this burst
                tasks = [
                    self.make_request(session, request_counter + i + 1)
                    for i in range(requests_in_burst)
                ]

                # Execute burst
                results = await asyncio.gather(*tasks)

                for result in results:
                    self.results.add_result(result)

                request_counter += requests_in_burst

                print(f"  Burst {burst_num + 1}/{num_bursts} completed "
                      f"({request_counter}/{self.total_requests} total requests)")

                # Delay before next burst (except after last burst)
                if request_counter < self.total_requests:
                    await asyncio.sleep(self.burst_delay)

            self.results.total_time = time.time() - start_time

    async def run(self):
        """Execute load test based on configured mode"""
        print(f"\n🎯 Target: {self.url}")
        print(f"📝 Mode: {self.mode.upper()}")
        print("-" * 60)

        if self.mode == "burst":
            await self.run_burst_mode()
        elif self.mode == "distributed":
            await self.run_distributed_mode()
        elif self.mode == "rafagas":
            await self.run_rafagas_mode()

        return self.results


def main():
    # Load environment variables from .env file
    load_dotenv()

    parser = argparse.ArgumentParser(
        description="Load Testing Script for API Throttling Verification",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Test with burst mode (all requests at once)
  python load_test.py --mode burst

  # Test with distributed mode (over 1 hour)
  python load_test.py --mode distributed

  # Test with distributed mode with custom 10s delay between requests
  python load_test.py --mode distributed --distributed-delay 10

  # Test with rafagas mode (bursts of 50 with 3s delay)
  python load_test.py --mode rafagas --burst-size 50 --burst-delay 3

  # Custom endpoint and number of requests
  python load_test.py --url https://api.example.com/endpoint --requests 100 --mode burst
        """
    )

    parser.add_argument(
        "--url",
        type=str,
        default=os.getenv("TARGET_URL", "https://api.example.com/endpoint"),
        help="Target endpoint URL (default: from .env or fallback example)"
    )

    parser.add_argument(
        "--requests",
        type=int,
        default=int(os.getenv("TOTAL_REQUESTS", "50")),
        help="Total number of requests to send (default: from .env or 50)"
    )

    parser.add_argument(
        "--mode",
        type=str,
        choices=["burst", "distributed", "rafagas"],
        default=os.getenv("MODE"),
        required=os.getenv("MODE") is None,  # Required only if not in .env
        help="Request mode: burst (all at once), distributed (over 1 hour), rafagas (bursts)"
    )

    parser.add_argument(
        "--burst-size",
        type=int,
        default=int(os.getenv("BURST_SIZE", "100")),
        help="Number of requests per burst in rafagas mode (default: from .env or 100)"
    )

    parser.add_argument(
        "--burst-delay",
        type=float,
        default=float(os.getenv("BURST_DELAY", "5.0")),
        help="Delay in seconds between bursts in rafagas mode (default: from .env or 5.0)"
    )

    parser.add_argument(
        "--distributed-delay",
        type=float,
        default=float(os.getenv("DISTRIBUTED_DELAY")) if os.getenv("DISTRIBUTED_DELAY") else None,
        help="Custom delay in seconds between requests in distributed mode (default: from .env or auto-calculated to spread over 1 hour)"
    )

    parser.add_argument(
        "--output",
        type=str,
        default=os.getenv("OUTPUT_FILE", "load_test_report.json"),
        help="Output file for detailed report (default: from .env or load_test_report.json)"
    )

    parser.add_argument(
        "--verify-ssl",
        action="store_true",
        default=os.getenv("VERIFY_SSL", "false").lower() in ("true", "1", "yes"),
        help="Enable SSL certificate verification (default: from .env or False for load testing)"
    )

    args = parser.parse_args()

    # Create and run load tester
    tester = LoadTester(
        url=args.url,
        total_requests=args.requests,
        mode=args.mode,
        burst_size=args.burst_size,
        burst_delay=args.burst_delay,
        distributed_delay=args.distributed_delay,
        verify_ssl=args.verify_ssl
    )

    # Run test
    results = asyncio.run(tester.run())

    # Print summary
    results.print_summary()

    # Save detailed report
    results.save_detailed_report(args.output)


if __name__ == "__main__":
    main()
