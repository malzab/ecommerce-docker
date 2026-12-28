from flask import Flask, jsonify, request
import psycopg2
import redis
import pika
import os
import json

app = Flask(__name__)

def get_db():
    return psycopg2.connect(
        host=os.getenv('DB_HOST', 'db'),
        database=os.getenv('DB_NAME', 'ecommerce'),
        user=os.getenv('DB_USER', 'postgres'),
        password=os.getenv('DB_PASSWORD', 'secret')
    )

def get_cache():
    return redis.Redis(host=os.getenv('REDIS_HOST', 'cache'), port=6379, decode_responses=True)

def publish_order(order_data):
    credentials = pika.PlainCredentials(
        os.getenv('RABBITMQ_USER', 'guest'),
        os.getenv('RABBITMQ_PASS', 'guest')
    )
    connection = pika.BlockingConnection(
        pika.ConnectionParameters(host=os.getenv('RABBITMQ_HOST', 'queue'), credentials=credentials)
    )
    channel = connection.channel()
    channel.queue_declare(queue='orders', durable=True)
    channel.basic_publish(
        exchange='',
        routing_key='orders',
        body=json.dumps(order_data),
        properties=pika.BasicProperties(delivery_mode=2)
    )
    connection.close()

@app.route('/api/products', methods=['GET'])
def get_products():
    r = get_cache()
    cached = r.get('products')
    if cached:
        return jsonify({"source": "cache", "products": json.loads(cached)})

    conn = get_db()
    cur = conn.cursor()
    cur.execute('SELECT id, name, price::float, stock FROM products ORDER BY id')
    products = [{"id": row[0], "name": row[1], "price": row[2], "stock": row[3]} for row in cur.fetchall()]
    cur.close()
    conn.close()

    r.setex('products', 60, json.dumps(products))
    return jsonify({"source": "database", "products": products})

@app.route('/api/products', methods=['POST'])
def create_product():
    data = request.get_json()
    name = data.get('name')
    price = float(data.get('price'))
    stock = int(data.get('stock'))

    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        'INSERT INTO products (name, price, stock) VALUES (%s, %s, %s) RETURNING id',
        (name, price, stock)
    )
    product_id = cur.fetchone()[0]
    conn.commit()
    cur.close()
    conn.close()

    get_cache().delete('products')
    return jsonify({"id": product_id, "message": "Product created"}), 201

@app.route('/api/orders', methods=['GET'])
def get_orders():
    conn = get_db()
    cur = conn.cursor()
    cur.execute('''
        SELECT o.id, p.name, o.quantity, o.status, o.created_at::text
        FROM orders o JOIN products p ON o.product_id = p.id
        ORDER BY o.created_at DESC
    ''')
    orders = [{"id": r[0], "product": r[1], "quantity": r[2], "status": r[3], "created_at": r[4]} for r in cur.fetchall()]
    cur.close()
    conn.close()
    return jsonify({"orders": orders})

@app.route('/api/orders', methods=['POST'])
def create_order():
    data = request.get_json()
    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        'INSERT INTO orders (product_id, quantity, status) VALUES (%s, %s, %s) RETURNING id',
        (data['product_id'], data['quantity'], 'pending')
    )
    order_id = cur.fetchone()[0]
    conn.commit()
    cur.close()
    conn.close()

    publish_order({"order_id": order_id, "product_id": data['product_id'], "quantity": data['quantity']})
    return jsonify({"id": order_id, "status": "queued"}), 201

@app.route('/health')
def health():
    return jsonify({"status": "ok"})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)