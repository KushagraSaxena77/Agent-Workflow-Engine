from app.workflows import registerSummarizationTools


def initializeApp():
    registerSummarizationTools()
    print("✓ Summarization tools registered")
    print("✓ Engine ready")


if __name__ == "__main__":
    initializeApp()
