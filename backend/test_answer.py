from app.rag.answer_generator import generate_contextual_answer


result = generate_contextual_answer(
    "Explain the difference between creatinine, BUN and eGFR."
)

print("\nQUESTION:")
print(result["question"])

print("\nGENERATED ANSWER:")
print(result["answer"])

print("\nSOURCES:")
for source in result["sources"]:
    print("-", source)
