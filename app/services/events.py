import json
from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

from kafka import KafkaProducer
from kafka.errors import KafkaError


class EventPublishError(RuntimeError):
    pass


class KafkaEventPublisher:
    def __init__(self, bootstrap_servers: str) -> None:
        self.bootstrap_servers = bootstrap_servers

    def publish(self, topic: str, document_id: UUID, document_type: str) -> None:
        event: dict[str, Any] = {
            "event_id": str(uuid4()),
            "event_type": topic,
            "occurred_at": datetime.now(UTC).isoformat(),
            "data": {"document_id": str(document_id), "document_type": document_type},
        }

        producer: KafkaProducer | None = None
        try:
            producer = KafkaProducer(
                bootstrap_servers=self.bootstrap_servers,
                acks="all",
                retries=3,
                key_serializer=lambda key: key.encode("utf-8"),
                value_serializer=lambda value: json.dumps(value).encode("utf-8"),
            )
            producer.send(topic, key=str(document_id), value=event).get(timeout=10)
            producer.flush(timeout=10)
        except (KafkaError, OSError, TimeoutError) as exc:
            raise EventPublishError(f"Unable to publish event to Kafka topic {topic}.") from exc
        finally:
            if producer is not None:
                producer.close(timeout=10)
