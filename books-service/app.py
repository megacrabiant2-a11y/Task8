import os
import json
import pika
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Optional

app = FastAPI(title="Books Service (Publisher)")

# Настройки RabbitMQ из переменных окружения
RABBITMQ_HOST = os.getenv("RABBITMQ_HOST", "localhost")

class Book(BaseModel):
    id: Optional[int] = None
    title: str
    author: str

books_db: List[Book] = [
    Book(id=1, title="1984", author="George Orwell")
]

def publish_event(event_type: str, data: dict):
    try:
        # Устанавливаем соединение с RabbitMQ
        connection = pika.BlockingConnection(pika.ConnectionParameters(host=RABBITMQ_HOST))
        channel = connection.channel()
        
        # Объявляем обменник типа fanout (рассылает всем подписчикам)
        channel.exchange_declare(exchange='book_exchange', exchange_type='fanout')
        
        # Формируем тело сообщения
        payload = {"event": event_type, "data": data}
        
        # Публикуем сообщение
        channel.basic_publish(
            exchange='book_exchange',
            routing_key='',
            body=json.dumps(payload)
        )
        print(f"📢 [Books Service] Отправлено событие в RabbitMQ: {event_type}")
        connection.close()
    except Exception as e:
        print(f"❌ [Books Service] Ошибка отправки в RabbitMQ: {e}")

@app.get("/books", response_model=List[Book])
def get_books():
    return books_db

@app.post("/books", response_model=Book, status_code=201)
def create_book(book: Book):
    book.id = max([b.id for b in books_db], default=0) + 1
    books_db.append(book)
    
    # АСИНХРОННОЕ УВЕДОМЛЕНИЕ: отправляем событие о новой книге
    publish_event("BookAdded", {"id": book.id, "title": book.title, "author": book.author})
    
    return book