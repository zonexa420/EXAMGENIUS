from sklearn.linear_model import LinearRegression

from database.db import get_exam_history, get_topic_results


def build_topic_performance(user_id):
    rows = get_topic_results(user_id)
    for row in rows:
        row["accuracy"] = (row["correct"] / row["total"] * 100) if row["total"] else 0
    return rows


def get_performance_insights(user_id):
    history = get_exam_history(user_id)
    topic_rows = build_topic_performance(user_id)
    weak_topics = {
        row["topic"]: row["accuracy"]
        for row in sorted(topic_rows, key=lambda item: item["accuracy"])
        if row["accuracy"] < 70
    }
    recommendations = []
    if weak_topics:
        recommendations.extend(
            f"Review {topic} and complete a short practice set (current accuracy: {accuracy:.0f}%)."
            for topic, accuracy in list(weak_topics.items())[:3]
        )
    else:
        recommendations.append("Keep a steady practice routine and try a harder difficulty level.")

    ml_prediction = None
    if len(history) >= 3:
        x_values = [[index] for index in range(len(history))]
        y_values = [row["percentage"] for row in history]
        model = LinearRegression()
        model.fit(x_values, y_values)
        ml_prediction = max(0.0, min(100.0, float(model.predict([[len(history)]])[0])))

    average = sum(row["percentage"] for row in history) / len(history) if history else 0.0
    return {
        "exam_count": len(history),
        "average_percentage": average,
        "weak_topics": weak_topics,
        "recommendations": recommendations,
        "ml_prediction": ml_prediction,
    }
