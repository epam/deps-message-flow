def test_message_uow_producer__without_uow__message_sent(
    message_uow_producer,
    message_factory,
    produced_messages,
):
    dist, message = "far", message_factory()

    message_uow_producer.send(dist, message)

    assert produced_messages == [(dist, message)]


def test_message_uow__uow_commited__message_sent(
    message_uow_producer,
    uow,
    message_factory,
    produced_messages,
):
    dist, message = "far", message_factory()

    with uow:
        message_uow_producer.send(dist, message)
        uow.commit()

    assert produced_messages == [(dist, message)]


def test_message_uow__uow_not_commited__nothing_sent(
    message_uow_producer,
    uow,
    message_factory,
    produced_messages,
):
    dist, message = "far", message_factory()

    with uow:
        message_uow_producer.send(dist, message)

    assert produced_messages == []


def test_message_uow__uow_rollbacked__nothing_sent(
    message_uow_producer,
    uow,
    message_factory,
    produced_messages,
):
    dist, message = "far", message_factory()

    with uow:
        message_uow_producer.send(dist, message)
        uow.rollback()

        uow.commit()

    assert produced_messages == []


def test_message_uow__nested_transactions(
    message_uow_producer,
    uow,
    message_factory,
    produced_messages,
):
    dist1, message1 = "far", message_factory()
    dist2, message2 = "far away", message_factory()
    dist3, message3 = "far far away", message_factory()

    with uow:
        with uow:
            message_uow_producer.send(dist1, message1)
            uow.commit()

        with uow:
            message_uow_producer.send(dist2, message2)
            uow.rollback()

        with uow:
            message_uow_producer.send(dist3, message3)
            uow.commit()

        uow.commit()

    expected_messages = [
        (dist1, message1),
        (dist3, message3),
    ]
    assert produced_messages == expected_messages
