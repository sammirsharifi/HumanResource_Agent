from langchain_openai import ChatOpenAI, OpenAIEmbeddings

from .config import load_settings


def create_chat_model() -> ChatOpenAI:
    settings = load_settings()

    return ChatOpenAI(
        model=settings.model,
        base_url=settings.base_url,
        api_key=settings.api_key,
        use_responses_api=settings.api_mode == "responses",
    )


def create_embeddings() -> OpenAIEmbeddings:
    settings = load_settings()

    return OpenAIEmbeddings(
        model=settings.embedding_model,
        base_url=settings.base_url,
        api_key=settings.api_key,
    )
