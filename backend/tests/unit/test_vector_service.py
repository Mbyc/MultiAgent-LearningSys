import pytest

from app.services import vector_service


@pytest.mark.asyncio
async def test_vector_service_store_search_and_isolation() -> None:
    vector_service._QDRANT_CLIENT = False
    vector_service._MEMORY_STORE.clear()

    await vector_service.store_knowledge_idempotent(
        content="Quantum computing uses qubits and superposition.",
        document_id="doc-1",
        user_id="user-1",
        metadata={"topic": "quantum"},
    )

    same_user_results = await vector_service.search_knowledge("qubits superposition", "user-1", top_k=5)
    other_user_results = await vector_service.search_knowledge("qubits superposition", "user-2", top_k=5)

    assert same_user_results
    assert other_user_results == []
    assert await vector_service.check_knowledge_empty("user-1") is False
    assert await vector_service.check_knowledge_empty("user-2") is True
