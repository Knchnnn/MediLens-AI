
from app.rag.answer_generator import generate_contextual_answer


# First question establishes the topic.
conversation_history = [
    {
        "role": "user",
        "content": "What is creatinine?"
    },
    {
        "role": "assistant",
        "content": (
            "Creatinine is a waste product produced "
            "by muscles. The kidneys filter it from blood."
        )
    }
]

# Follow-up question uses the word "it".
question = "What happens if it is high?"

result = generate_contextual_answer(
    question=question,
    conversation_history=conversation_history
)

print("\n========== CONVERSATION RAG TEST ==========")

print("\nQUESTION:")
print(result["question"])

print("\nGENERATED ANSWER:")
print(result["answer"])

print("\nSOURCES:")
for source in result["sources"]:
    print("-", source)

print("\nRETRIEVAL QUALITY:")
print(result["retrieval_quality"])

print("\n===========================================")
