import os
import sys
import time
import json
import pika

RABBITMQ_HOST = os.getenv("RABBITMQ_HOST", "localhost")

def main():
    print("⏳ [Notifications Service] Подключение к RabbitMQ...")
    
    # Небольшой цикл ожидания, пока брокер RabbitMQ окончательно запустится внутри Docker
    connection = None
    for _ in range(10):
        try:
            connection = pika.BlockingConnection(pika.ConnectionParameters(host=RABBITMQ_HOST))
            break
        except pika.exceptions.AMQPConnectionError:
            time.sleep(2)
            
    if not connection:
        print("❌ Не удалось подключиться к RabbitMQ. Выход.")
        sys.exit(1)

    channel = connection.channel()

    # Создаем обменник (на случай, если этот сервис стартовал раньше сервиса книг)
    channel.exchange_declare(exchange='book_exchange', exchange_type='fanout')

    # Объявляем временную эксклюзивную очередь для этого сервиса
    result = channel.queue_declare(queue='notifications_queue', durable=True)
    queue_name = result.method.queue

    # Связываем очередь с обменником
    channel.queue_bind(exchange='book_exchange', queue=queue_name)

    print("🔔 [Notifications Service] Успешно запущен. Ожидание уведомлений о книгах. Для выхода нажмите Ctrl+C")

    # Функция-колбэк, которая срабатывает при приеме сообщения
    def callback(ch, method, properties, body):
        event_data = json.loads(body)
        event_type = event_data.get("event")
        book_info = event_data.get("data", {})
        
        print("\n=============================================")
        print(f"📩 [УВЕДОМЛЕНИЕ] Получено событие: {event_type}")
        print(f"📖 Книга: \"{book_info.get('title')}\"")
        print(f"✍️ Автор: {book_info.get('author')}")
        print(f"🆔 ID в системе: {book_info.get('id')}")
        print("=============================================\n", flush=True)

    # Регистрируем консьюмера
    channel.basic_consume(queue=queue_name, on_message_callback=callback, auto_ack=True)
    channel.start_consuming()

if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print('🛑 Сервис уведомлений остановлен.')
        sys.exit(0)
