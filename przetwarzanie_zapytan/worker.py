import pika
import psycopg2
import json
import os
import time

def get_db():
    return psycopg2.connect(
        host=os.getenv('DB_HOST', 'db'),
        database=os.getenv('DB_NAME', 'ecommerce'),
        user=os.getenv('DB_USER', 'postgres'),
        password=os.getenv('DB_PASSWORD', 'secret')
    )

def callback(ch, method, properties, body):
    order = json.loads(body)
    print(f"Przetwarzam zamówienie #{order['order_id']}...", flush=True)
    time.sleep(3)

    conn = get_db()
    cur = conn.cursor()
    cur.execute("UPDATE orders SET status = 'completed' WHERE id = %s", (order['order_id'],))
    conn.commit()
    cur.close()
    conn.close()

    print(f"Zamówienie #{order['order_id']} zrealizowane!", flush=True)
    ch.basic_ack(delivery_tag=method.delivery_tag)

def main():
    credentials = pika.PlainCredentials(
        os.getenv('RABBITMQ_USER', 'guest'),
        os.getenv('RABBITMQ_PASS', 'guest')
    )
    params = pika.ConnectionParameters(host=os.getenv('RABBITMQ_HOST', 'queue'), credentials=credentials)
    
    while True:
        try:
            connection = pika.BlockingConnection(params)
            break
        except pika.exceptions.AMQPConnectionError:
            print("Czekam na RabbitMQ...", flush=True)
            time.sleep(3)

    channel = connection.channel()
    channel.queue_declare(queue='orders', durable=True)
    channel.basic_qos(prefetch_count=1)
    channel.basic_consume(queue='orders', on_message_callback=callback)
    print("Worker nasłuchuje na kolejce 'orders'...", flush=True)
    channel.start_consuming()

if __name__ == '__main__':
    main()