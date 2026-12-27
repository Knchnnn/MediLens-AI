
from app.rag.answer_generator import generate_contextual_answer


questions = [
    "How are creatinine and kidney function related?",
    "What is the relationship between BUN and kidney function?",
    "What does eGFR tell us about kidney function?"
]


for question in questions:

    print("\n" + "=" * 60)
    print("QUESTION:")
    print(question)

    try:

        result = generate_contextual_answer(
            question=question
        )

        print("\nGEMINI ANSWER:")
        print(result.get("answer"))

        print("\nCHROMADB SOURCES:")
        print(result.get("sources"))

        print("\nRETRIEVAL QUALITY:")
        print(result.get("retrieval_quality"))

        print("\nKNOWLEDGE GRAPH RETRIEVAL:")
        print(result.get("graph_retrieval"))

    except Exception as error:

        print("\nTEST FAILED:")
        print(str(error))


print("\nGraph-enhanced Gemini RAG testing completed.")
