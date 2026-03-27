#!/usr/bin/env python3
"""
Load Testing Dashboard - Streamlit App
Visualizes load testing results from JSON reports
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import json
from pathlib import Path
from datetime import datetime


def load_report(file_path: str) -> dict:
    """Load JSON report file"""
    with open(file_path, 'r') as f:
        return json.load(f)


def create_summary_metrics(summary: dict):
    """Display summary metrics as KPI cards"""
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric(
            label="Total Requests",
            value=summary['total_requests']
        )

    with col2:
        success_rate = (summary['successful_requests'] / summary['total_requests'] * 100) if summary['total_requests'] > 0 else 0
        st.metric(
            label="Successful",
            value=summary['successful_requests'],
            delta=f"{success_rate:.1f}%"
        )

    with col3:
        st.metric(
            label="Throttled",
            value=summary['throttled_requests'],
            delta="⚠️" if summary['throttled_requests'] > 0 else None
        )

    with col4:
        st.metric(
            label="Total Time",
            value=f"{summary['total_time']:.2f}s"
        )

    # Second row
    col5, col6, col7, col8 = st.columns(4)

    with col5:
        st.metric(
            label="Failed",
            value=summary['failed_requests']
        )

    with col6:
        if summary['first_throttle_at']:
            st.metric(
                label="First Throttle At",
                value=f"#{summary['first_throttle_at']}"
            )
        else:
            st.metric(
                label="First Throttle At",
                value="N/A"
            )

    with col7:
        avg_time = summary['total_time'] / summary['total_requests'] if summary['total_requests'] > 0 else 0
        st.metric(
            label="Avg Response Time",
            value=f"{avg_time:.3f}s"
        )

    with col8:
        rps = summary['total_requests'] / summary['total_time'] if summary['total_time'] > 0 else 0
        st.metric(
            label="Requests/Second",
            value=f"{rps:.2f}"
        )


def create_status_distribution(df: pd.DataFrame):
    """Create status code distribution chart"""
    status_counts = df['status'].value_counts().reset_index()
    status_counts.columns = ['Status Code', 'Count']

    # Map status codes to categories
    def categorize_status(status):
        if status == 200:
            return '200 - Success'
        elif status == 429:
            return '429 - Throttled'
        elif status == 503:
            return '503 - Service Unavailable'
        elif status == 0:
            return '0 - Connection Error'
        else:
            return f'{status} - Other'

    status_counts['Category'] = status_counts['Status Code'].apply(categorize_status)

    fig = px.pie(
        status_counts,
        values='Count',
        names='Category',
        title='Status Code Distribution',
        color='Category',
        color_discrete_map={
            '200 - Success': '#00CC96',
            '429 - Throttled': '#FFA15A',
            '503 - Service Unavailable': '#FF6692',
            '0 - Connection Error': '#EF553B',
        }
    )

    st.plotly_chart(fig, use_container_width=True)


def create_response_time_timeline(df: pd.DataFrame):
    """Create response time timeline chart"""
    fig = go.Figure()

    # Color by status
    colors = df['status'].apply(lambda x: '#00CC96' if x == 200 else '#EF553B')

    fig.add_trace(go.Scatter(
        x=df['number'],
        y=df['time'],
        mode='markers',
        marker=dict(
            color=colors,
            size=8,
            line=dict(width=1, color='white')
        ),
        text=df.apply(lambda row: f"Request #{row['number']}<br>Status: {row['status']}<br>Time: {row['time']:.3f}s", axis=1),
        hovertemplate='%{text}<extra></extra>'
    ))

    fig.update_layout(
        title='Response Time Timeline',
        xaxis_title='Request Number',
        yaxis_title='Response Time (seconds)',
        hovermode='closest'
    )

    st.plotly_chart(fig, use_container_width=True)


def create_response_time_histogram(df: pd.DataFrame):
    """Create response time distribution histogram"""
    fig = px.histogram(
        df[df['status'] == 200],  # Only successful requests
        x='time',
        nbins=50,
        title='Response Time Distribution (Successful Requests)',
        labels={'time': 'Response Time (seconds)', 'count': 'Frequency'},
        color_discrete_sequence=['#00CC96']
    )

    # Add mean line
    mean_time = df[df['status'] == 200]['time'].mean()
    fig.add_vline(
        x=mean_time,
        line_dash="dash",
        line_color="red",
        annotation_text=f"Mean: {mean_time:.3f}s",
        annotation_position="top"
    )

    st.plotly_chart(fig, use_container_width=True)


def create_response_analysis(df: pd.DataFrame):
    """Analyze response body duplicates and patterns"""
    st.subheader("🔬 Response Analysis")

    # Filter out empty/null responses
    responses_df = df[df['response'].notna() & (df['response'] != '')].copy()

    if len(responses_df) == 0:
        st.warning("No response bodies found in the data")
        return

    # Calculate unique vs duplicate responses
    total_responses = len(responses_df)
    unique_responses = responses_df['response'].nunique()
    duplicate_responses = total_responses - unique_responses

    # Get response counts
    response_counts = responses_df['response'].value_counts()
    most_common_response = response_counts.index[0] if len(response_counts) > 0 else None
    most_common_count = response_counts.iloc[0] if len(response_counts) > 0 else 0

    # Display summary metrics
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric(
            label="Total Responses",
            value=total_responses
        )

    with col2:
        st.metric(
            label="Unique Responses",
            value=unique_responses
        )

    with col3:
        st.metric(
            label="Duplicate Responses",
            value=duplicate_responses,
            delta=f"{(duplicate_responses/total_responses*100):.1f}%" if total_responses > 0 else "0%"
        )

    with col4:
        st.metric(
            label="Most Common Count",
            value=most_common_count
        )

    # Display detailed response frequency analysis
    with st.expander("📊 Response Frequency Details", expanded=True):
        st.write(f"**Showing all {len(response_counts)} unique response patterns:**")

        # Create a dataframe for display
        response_analysis = []
        for idx, (response_body, count) in enumerate(response_counts.items(), 1):
            # Truncate long responses for display
            truncated_response = response_body[:200] + "..." if len(response_body) > 200 else response_body

            # Try to parse as JSON for better display
            try:
                json_obj = json.loads(response_body)
                display_response = json.dumps(json_obj, indent=2)[:200] + "..." if len(json.dumps(json_obj)) > 200 else json.dumps(json_obj, indent=2)
            except:
                display_response = truncated_response

            percentage = (count / total_responses * 100)

            response_analysis.append({
                'Rank': idx,
                'Count': count,
                'Percentage': f"{percentage:.1f}%",
                'Response Preview': display_response,
                'Full Length': len(response_body)
            })

        analysis_df = pd.DataFrame(response_analysis)

        st.dataframe(
            analysis_df,
            use_container_width=True,
            hide_index=True,
            column_config={
                'Response Preview': st.column_config.TextColumn(
                    'Response Preview',
                    width='large'
                )
            }
        )

        # Most common response viewer
        if most_common_response:
            st.markdown("---")
            st.write(f"**Most Common Response (appears {most_common_count} times):**")
            try:
                # Try to parse as JSON for better formatting
                response_json = json.loads(most_common_response)
                st.json(response_json)
            except:
                # If not JSON, show as text
                st.code(most_common_response)


def create_requests_table(df: pd.DataFrame):
    """Create interactive requests table"""
    st.subheader("📋 Request Details")

    # Filters
    col1, col2, col3 = st.columns(3)

    with col1:
        status_filter = st.multiselect(
            "Filter by Status",
            options=sorted(df['status'].unique()),
            default=None
        )

    with col2:
        min_time = float(df['time'].min())
        max_time = float(df['time'].max())
        time_range = st.slider(
            "Response Time Range (seconds)",
            min_value=min_time,
            max_value=max_time,
            value=(min_time, max_time)
        )

    with col3:
        search_term = st.text_input("Search in response/error", "")

    # Apply filters
    filtered_df = df.copy()

    if status_filter:
        filtered_df = filtered_df[filtered_df['status'].isin(status_filter)]

    filtered_df = filtered_df[
        (filtered_df['time'] >= time_range[0]) &
        (filtered_df['time'] <= time_range[1])
    ]

    if search_term:
        filtered_df = filtered_df[
            filtered_df['response'].fillna('').str.contains(search_term, case=False, na=False) |
            filtered_df['error'].fillna('').str.contains(search_term, case=False, na=False)
        ]

    st.write(f"Showing {len(filtered_df)} of {len(df)} requests")

    # Display table
    display_df = filtered_df[['number', 'status', 'time', 'timestamp', 'error']].copy()
    display_df['time'] = display_df['time'].apply(lambda x: f"{x:.3f}s")
    display_df.columns = ['Request #', 'Status', 'Response Time', 'Timestamp', 'Error']

    st.dataframe(
        display_df,
        use_container_width=True,
        hide_index=True
    )

    # Response viewer
    if len(filtered_df) > 0:
        st.subheader("🔍 Response Viewer")
        selected_request = st.selectbox(
            "Select request to view response",
            options=filtered_df['number'].tolist(),
            format_func=lambda x: f"Request #{x} - Status {filtered_df[filtered_df['number']==x]['status'].values[0]}"
        )

        if selected_request:
            request_data = filtered_df[filtered_df['number'] == selected_request].iloc[0]

            col1, col2 = st.columns(2)
            with col1:
                st.write("**Request Details:**")
                st.json({
                    "request_number": int(request_data['number']),
                    "status_code": int(request_data['status']),
                    "response_time": f"{request_data['time']:.3f}s",
                    "timestamp": request_data['timestamp']
                })

            with col2:
                if request_data['error']:
                    st.write("**Error:**")
                    st.error(request_data['error'])
                else:
                    st.write("**Status:**")
                    st.success("No errors")

            if request_data['response']:
                st.write("**Response Body:**")
                try:
                    # Try to parse as JSON for better formatting
                    response_json = json.loads(request_data['response'])
                    st.json(response_json)
                except:
                    # If not JSON, show as text
                    st.code(request_data['response'])


def main():
    st.set_page_config(
        page_title="Load Testing Dashboard",
        page_icon="📊",
        layout="wide"
    )

    st.title("📊 Load Testing Dashboard")
    st.markdown("---")

    # File selector
    default_file = "load_test_report.json"

    # Sidebar
    with st.sidebar:
        st.header("⚙️ Settings")

        # File upload or path input
        upload_option = st.radio(
            "Report Source",
            ["Upload File", "Use File Path"]
        )

        report_file = None

        if upload_option == "Upload File":
            uploaded_file = st.file_uploader("Upload JSON report", type=['json'])
            if uploaded_file:
                report_file = uploaded_file
        else:
            file_path = st.text_input("Report file path", default_file)
            if file_path and Path(file_path).exists():
                report_file = file_path
            elif file_path:
                st.error(f"File not found: {file_path}")

        st.markdown("---")
        st.markdown("### 📖 About")
        st.markdown("""
        This dashboard visualizes load testing results from the Python load testing script.

        **Features:**
        - Summary metrics and KPIs
        - Status code distribution
        - Response time analytics
        - Interactive request explorer
        - Response body viewer
        """)

    # Main content
    if report_file:
        try:
            # Load data
            if isinstance(report_file, str):
                data = load_report(report_file)
            else:
                data = json.load(report_file)

            summary = data['summary']
            requests_data = data['requests']

            # Create DataFrame
            df = pd.DataFrame(requests_data)
            df['timestamp'] = pd.to_datetime(df['timestamp'])

            # Display metrics
            st.header("📈 Summary Metrics")
            create_summary_metrics(summary)

            st.markdown("---")

            # Charts
            col1, col2 = st.columns(2)

            with col1:
                create_status_distribution(df)

            with col2:
                create_response_time_histogram(df)

            st.markdown("---")

            create_response_time_timeline(df)

            st.markdown("---")

            # Response analysis
            create_response_analysis(df)

            st.markdown("---")

            # Requests table
            create_requests_table(df)

        except Exception as e:
            st.error(f"Error loading report: {str(e)}")
            st.exception(e)
    else:
        # Welcome message
        st.info("👈 Upload a report file or specify the path in the sidebar to get started")

        st.markdown("""
        ### 🚀 Quick Start

        1. Run a load test:
           ```bash
           python load_test.py --mode burst --requests 100
           ```

        2. Load the report in this dashboard:
           - Upload the generated `load_test_report.json`, or
           - Enter the file path in the sidebar

        3. Explore the results with interactive charts and tables!
        """)


if __name__ == "__main__":
    main()
