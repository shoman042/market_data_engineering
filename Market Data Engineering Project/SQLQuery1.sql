
CREATE DATABASE pro;
GO
USE pro;
GO

CREATE TABLE customers (
    id INT PRIMARY KEY,
    first_name NVARCHAR(100),
    last_name NVARCHAR(100),
    address NVARCHAR(255)
);

CREATE TABLE products (
    id INT PRIMARY KEY,
    name NVARCHAR(100),
    price DECIMAL(10,2)
);

CREATE TABLE orders (
    transaction_id INT PRIMARY KEY,
    product_name NVARCHAR(100),
    amount DECIMAL(10,2),
    customer_full_name NVARCHAR(200),
    transaction_date DATE,
    branch NVARCHAR(50)
);

SELECT TOP 10 * FROM orders;
SELECT COUNT(*) FROM orders; --دا تست من عندي عشان اتاكد

SELECT 
    'قبل/بعد' AS stage,
    p.id,
    p.name AS product_name,
    p.price AS product_price,
    COUNT(o.transaction_id) AS total_orders,
    SUM(o.amount) AS total_amount
FROM products p
LEFT JOIN orders o ON o.product_name = p.name
WHERE p.id = 10
GROUP BY p.id, p.name, p.price
ORDER BY p.id;



SELECT 
    TOP 10 o.transaction_id,
    o.product_name,
    o.amount,
    o.customer_full_name,
    o.transaction_date,
    o.branch
FROM orders o
JOIN products p ON o.product_name = p.name
WHERE p.id = 10
ORDER BY o.transaction_id DESC;




-- ===========================================================
-- اختبار الفرق قبل وبعد التحديث للمنتج id = 10
-- ===========================================================

-- نفترض إنك سجلت السعر القديم في متغير (مثال)
DECLARE @old_price DECIMAL(10,2);
SELECT @old_price = price FROM products WHERE id = 10;

-- جدول يظهر الفرق لكل طلب مرتبط بالمنتج
SELECT 
    o.transaction_id,
    o.product_name,
    @old_price AS old_price,
    p.price AS new_price,
    o.amount AS old_amount,
    (o.quantity * p.price) AS new_amount,
    ((o.quantity * p.price) - o.amount) AS amount_difference,
    o.customer_full_name,
    o.transaction_date,
    o.branch
FROM orders o
JOIN products p ON o.product_name = p.name
WHERE p.id = 10
ORDER BY o.transaction_id DESC;
