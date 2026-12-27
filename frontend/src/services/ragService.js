
const API_URL = "http://127.0.0.1:8000";

export async function askMedicalQuestion(
  question,
  conversationHistory = []
) {
  const response = await fetch(`${API_URL}/api/ask`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      question: question.trim(),
      conversation_history: conversationHistory,
    }),
  });

  const data = await response.json();

  if (!response.ok) {
    throw new Error(
      data.detail || "Unable to generate an answer."
    );
  }

  return data;
}
