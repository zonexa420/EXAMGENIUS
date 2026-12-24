import pandas as pd
import plotly.express as px
import streamlit as st


def render_score_chart(history):
    frame = pd.DataFrame(history)
    frame["Exam"] = range(1, len(frame) + 1)
    figure = px.line(
        frame,
        x="Exam",
        y="percentage",
        markers=True,
        hover_data=["title", "completed_at"],
        labels={"percentage": "Score (%)"},
        title="Exam score trend",
    )
    figure.update_traces(
        line_color="#6256d9",
        marker_size=9,
        line_width=3,
        fill="tozeroy",
        fillcolor="rgba(98, 86, 217, 0.08)",
    )
    figure.update_yaxes(range=[0, 100])
    figure.update_layout(
        margin=dict(l=8, r=8, t=25, b=8),
        plot_bgcolor="white",
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#536079"),
        xaxis=dict(showgrid=False, zeroline=False),
        yaxis=dict(gridcolor="#edf0f6", zeroline=False),
    )
    st.plotly_chart(figure, use_container_width=True)


def render_subject_chart(subject_results):
    frame = pd.DataFrame(subject_results)
    if frame.empty:
        st.info("Subject analytics will appear after your first completed exam.")
        return
    figure = px.bar(
        frame.sort_values("accuracy"),
        x="accuracy",
        y="subject",
        orientation="h",
        labels={"accuracy": "Accuracy (%)", "subject": ""},
        range_x=[0, 100],
        color="accuracy",
        color_continuous_scale=["#c7c3fa", "#8174e9", "#4d83e7"],
        hover_data=["correct", "total"],
    )
    figure.update_layout(
        margin=dict(l=8, r=8, t=10, b=8),
        coloraxis_showscale=False,
        plot_bgcolor="white",
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#536079"),
        xaxis=dict(gridcolor="#edf0f6", zeroline=False),
        yaxis=dict(showgrid=False, zeroline=False),
    )
    st.plotly_chart(figure, use_container_width=True)


def render_topic_chart(topic_results):
    frame = pd.DataFrame(topic_results)
    if frame.empty:
        return
    figure = px.bar(
        frame.sort_values("accuracy"),
        x="accuracy",
        y="topic",
        orientation="h",
        labels={"accuracy": "Accuracy (%)", "topic": "Topic"},
        title="Topic accuracy",
        range_x=[0, 100],
        color="accuracy",
        color_continuous_scale=["#c7c3fa", "#8174e9", "#4d83e7"],
    )
    figure.update_layout(
        margin=dict(l=8, r=8, t=20, b=8),
        coloraxis_showscale=False,
        plot_bgcolor="white",
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#536079"),
        xaxis=dict(gridcolor="#edf0f6", zeroline=False),
        yaxis=dict(showgrid=False, zeroline=False),
    )
    st.plotly_chart(figure, use_container_width=True)
