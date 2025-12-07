import psycopg2
from tabulate import tabulate

DB_PARAMS = {
    'host': '127.0.0.1',
    'port': '5433',
    'user': 'shop_user',
    'password': 'shop_pass',
    'database': 'shop_db'
}

def execute_query(query, params=None):
    conn = psycopg2.connect(**DB_PARAMS)
    cur = conn.cursor()
    
    if params:
        cur.execute(query, params)
    else:
        cur.execute(query)
    
    # Отримати назви колонок
    columns = [desc[0] for desc in cur.description]
    # Отримати дані
    results = cur.fetchall()
    
    cur.close()
    conn.close()
    
    return columns, results

def print_table(title, columns, data):
    print(f"\n{'='*80}")
    print(f"{title:^80}")
    print(f"{'='*80}")
    if data:
        print(tabulate(data, headers=columns, tablefmt='grid'))
    else:
        print("Немає даних")
    print()

def show_all_tables():
    print("\n" + "="*80)
    print("СТРУКТУРА ТА ДАНІ ВСІХ ТАБЛИЦЬ".center(80))
    print("="*80)
    
    # Таблиця Клієнти
    columns, data = execute_query("SELECT * FROM clients ORDER BY client_id")
    print_table("ТАБЛИЦЯ: КЛІЄНТИ", columns, data)
    
    # Таблиця Товари
    columns, data = execute_query("SELECT * FROM products ORDER BY product_id")
    print_table("ТАБЛИЦЯ: ТОВАРИ", columns, data)
    
    # Таблиця Продажі
    columns, data = execute_query("SELECT * FROM sales ORDER BY sale_id")
    print_table("ТАБЛИЦЯ: ПРОДАЖІ", columns, data)

def query1_cash_sales():
    query = """
        SELECT 
            s.sale_id AS "Код продажу",
            s.sale_date AS "Дата",
            c.company_name AS "Клієнт",
            p.product_name AS "Товар",
            s.quantity_sold AS "Кількість",
            s.discount AS "Знижка %",
            s.delivery_required AS "Доставка"
        FROM sales s
        JOIN clients c ON s.client_id = c.client_id
        JOIN products p ON s.product_id = p.product_id
        WHERE s.payment_type = 'Готівковий'
        ORDER BY c.company_name
    """
    columns, data = execute_query(query)
    print_table("ЗАПИТ 1: Продажі оплачені готівкою (відсортовано за назвою клієнта)", columns, data)

def query2_delivery_required():
    query = """
        SELECT 
            s.sale_id AS "Код продажу",
            s.sale_date AS "Дата",
            c.company_name AS "Клієнт",
            p.product_name AS "Товар",
            s.quantity_sold AS "Кількість",
            s.delivery_cost AS "Вартість доставки",
            s.payment_type AS "Форма оплати"
        FROM sales s
        JOIN clients c ON s.client_id = c.client_id
        JOIN products p ON s.product_id = p.product_id
        WHERE s.delivery_required = TRUE
        ORDER BY s.sale_date
    """
    columns, data = execute_query(query)
    print_table("ЗАПИТ 2: Продажі з доставкою", columns, data)

def query3_total_with_discount():
    query = """
        SELECT 
            c.company_name AS "Клієнт",
            ROUND(SUM(p.price * s.quantity_sold)::numeric, 2) AS "Сума без знижки",
            ROUND(AVG(s.discount)::numeric, 2) AS "Середня знижка %",
            ROUND(SUM(p.price * s.quantity_sold * (1 - s.discount/100))::numeric, 2) AS "Сума зі знижкою",
            ROUND(SUM(s.delivery_cost)::numeric, 2) AS "Вартість доставки",
            ROUND(SUM(p.price * s.quantity_sold * (1 - s.discount/100) + s.delivery_cost)::numeric, 2) AS "Всього до сплати"
        FROM sales s
        JOIN clients c ON s.client_id = c.client_id
        JOIN products p ON s.product_id = p.product_id
        GROUP BY c.company_name
        ORDER BY c.company_name
    """
    columns, data = execute_query(query)
    print_table("ЗАПИТ 3: Сума до сплати з урахуванням знижки та доставки", columns, data)

def query4_client_purchases(client_name):
    query = """
        SELECT 
            s.sale_id AS "Код продажу",
            s.sale_date AS "Дата",
            p.product_name AS "Товар",
            s.quantity_sold AS "Кількість",
            p.price AS "Ціна",
            s.discount AS "Знижка %",
            ROUND((p.price * s.quantity_sold * (1 - s.discount/100))::numeric, 2) AS "Сума зі знижкою",
            s.payment_type AS "Оплата",
            s.delivery_required AS "Доставка",
            s.delivery_cost AS "Вартість доставки"
        FROM sales s
        JOIN clients c ON s.client_id = c.client_id
        JOIN products p ON s.product_id = p.product_id
        WHERE c.company_name ILIKE %s
        ORDER BY s.sale_date DESC
    """
    columns, data = execute_query(query, (f'%{client_name}%',))
    print_table(f"ЗАПИТ 4: Покупки клієнта '{client_name}'", columns, data)

def query5_purchase_count():
    query = """
        SELECT 
            c.company_name AS "Клієнт",
            c.entity_type AS "Тип",
            COUNT(s.sale_id) AS "Кількість покупок",
            ROUND(SUM(p.price * s.quantity_sold * (1 - s.discount/100))::numeric, 2) AS "Загальна сума"
        FROM clients c
        LEFT JOIN sales s ON c.client_id = s.client_id
        LEFT JOIN products p ON s.product_id = p.product_id
        GROUP BY c.company_name, c.entity_type
        ORDER BY COUNT(s.sale_id) DESC
    """
    columns, data = execute_query(query)
    print_table("ЗАПИТ 5: Кількість покупок кожного клієнта", columns, data)

def query6_payment_crosstab():
    query = """
        SELECT 
            c.company_name AS "Клієнт",
            COALESCE(ROUND(SUM(CASE WHEN s.payment_type = 'Готівковий' 
                THEN p.price * s.quantity_sold * (1 - s.discount/100) END)::numeric, 2), 0) AS "Готівкою",
            COALESCE(ROUND(SUM(CASE WHEN s.payment_type = 'Безготівковий' 
                THEN p.price * s.quantity_sold * (1 - s.discount/100) END)::numeric, 2), 0) AS "Безготівково",
            COALESCE(ROUND(SUM(p.price * s.quantity_sold * (1 - s.discount/100))::numeric, 2), 0) AS "Всього"
        FROM clients c
        LEFT JOIN sales s ON c.client_id = s.client_id
        LEFT JOIN products p ON s.product_id = p.product_id
        GROUP BY c.company_name
        ORDER BY c.company_name
    """
    columns, data = execute_query(query)
    print_table("ЗАПИТ 6: Сума за типом оплати (перехресний запит)", columns, data)

def main():
    print("\n" + "="*80)
    print("СИСТЕМА УПРАВЛІННЯ БАЗОЮ ДАНИХ МАГАЗИНУ".center(80))
    print("="*80)
    
    # Показати всі таблиці
    show_all_tables()
    
    # Виконати всі запити
    print("\n" + "="*80)
    print("ВИКОНАННЯ SQL ЗАПИТІВ".center(80))
    print("="*80)
    
    query1_cash_sales()
    query2_delivery_required()
    query3_total_with_discount()
    query4_client_purchases("Будмаркет")  # Приклад параметру
    query5_purchase_count()
    query6_payment_crosstab()
    
    print("\n" + "="*80)
    print("ВИКОНАННЯ ЗАВЕРШЕНО".center(80))
    print("="*80 + "\n")

if __name__ == "__main__":
    main()