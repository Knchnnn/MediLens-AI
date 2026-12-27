
from app.rag.answer_generator import generate_contextual_answer


test_cases = [
    {
        "topic": "Creatinine",
        "history": [
            {
                "role": "user",
                "content": "What is creatinine?"
            }
        ],
        "question": "What happens if it is high?"
    },
    {
        "topic": "Blood Glucose",
        "history": [
            {
                "role": "user",
                "content": "What is blood glucose?"
            }
        ],
        "question": "What happens if it is low?"
    },
    {
        "topic": "Hemoglobin",
        "history": [
            {
                "role": "user",
                "content": "What is hemoglobin?"
            }
        ],
        "question": "Why is it important?"
    }
]


for index, test in enumerate(test_cases, start=1):

    print("\n" + "=" * 55)
    print(f"TEST {index}: {test['topic']}")
    print("=" * 55)

    result = generate_contextual_answer(
        question=test["question"],
        conversation_history=test["history"]
    )

    print("\nQUESTION:")
    print(result["question"])

    print("\nANSWER:")
    print(result["answer"])

    print("\nSOURCES:")
    print(result["sources"])

    print("\nRETRIEVAL QUALITY:")
    print(result["retrieval_quality"])

print("\nALL CONVERSATION TESTS COMPLETED!")
