import pytest
from transactional_messaging import MessageInfo


@pytest.fixture
def repo(message_repo):
    return message_repo


@pytest.mark.to
def test_message_repository__basic(uow, repo):
    message = MessageInfo(
        destination="faraway",
        payload=b"[someting]",
        headers={"Autorisation": "token"},
    )

    with uow:
        repo.insert(message)
        uow.commit()

    with uow:
        messages = list(repo.get_all())

        assert len(messages) == 1

        message.pk = messages[0].pk
        assert message == messages[0]

    with uow:
        repo.remove(message.pk)
        uow.commit()

    with uow:
        messages = list(repo.get_all())

        assert len(messages) == 0


@pytest.mark.to
def test_message_repository__lazy_load_with_changing(uow, repo):
    message = MessageInfo(
        destination="faraway",
        payload=b"[someting]",
        headers={"Autorisation": "token"},
    )

    n = 100
    half_n = n // 2

    with uow:
        for _ in range(n):
            repo.insert(message)

        uow.commit()

    with uow:
        message_iter = repo.get_all()

        for _ in range(half_n):
            message = next(message_iter)
            repo.remove(message.pk)

        uow.commit()

    with uow:
        for _ in range(half_n):
            message = next(message_iter)
            repo.remove(message.pk)

        uow.commit()

    messages = list(repo.get_all())
    assert len(messages) == 0
