import pytest
from deps_kafka.client.kafka_producer import KafkaProducerClient

import tests.integration.deps_kafka.config as config
from tests.integration.deps_kafka.kafka_utils import read_from_topic


@pytest.mark.kafka
def test_producer__publish_message__message_published():
    data = b"Test producer message"
    topic = "test_producer_topic"
    producer = KafkaProducerClient({"bootstrap.servers": config.servers})
    producer.publish(topic, data)

    assert read_from_topic(config.servers, "producer_test", topic)[1] == data
