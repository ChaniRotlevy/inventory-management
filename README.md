# מערכת לניהול מלאי והזמנות (Inventory & Order Management System)

פרויקט מסכם בפייתון | הוגש על ידי: חני רוטלוי

## תיאור המערכת

מערכת Backend לניהול עסק קטן: מוצרים, לקוחות, הזמנות ומלאי, כולל דוחות וגרפים.
המערכת בנויה כ-API באמצעות FastAPI, ושומרת את הנתונים ב-SQLite.

## מטרת המערכת

לאפשר לבעל עסק לנהל את המוצרים והמלאי, ליצור הזמנות ללקוחות, לעקוב אחר מכירות ולהפיק דוחות סטטיסטיים.

## יכולות מרכזיות

- **מוצרים:** הוספה, עדכון, מחיקה, חיפוש, סינון לפי קטגוריה וטווח מחירים, מיון, ומוצרים במלאי נמוך.
- **לקוחות:** ניהול לקוחות, ולידציית אימייל (Regex), והצגת ההזמנות של כל לקוח.
- **הזמנות:** יצירה עם כמה מוצרים, חישוב סכום בצד השרת, ביטול, ועדכון סטטוס לפי מעברים חוקיים.
- **מלאי:** הוספה והפחתה, והיסטוריית תנועות מלאי מלאה.
- **דוחות וגרפים:** Pandas ו-NumPy לניתוח, ושלושה גרפים ב-Matplotlib.
- **ייבוא וייצוא:** ייבוא מוצרים מ-CSV ולקוחות מ-JSON, וייצוא ל-CSV ול-Excel.

## מבנה התיקיות

```text
inventory_management/
├── main.py                 # הפעלת השרת וטיפול מרוכז בשגיאות
├── database/               # חיבור, יצירת טבלאות, שאילתות SQL
├── models/                 # מחלקות: Product, Customer, Order, OrderItem, InventoryTransaction
├── schemas/                # מודלים של Pydantic (קלט ופלט ה-API)
├── services/               # לוגיקה עסקית (כולל InventoryManager, OrderManager, ReportGenerator)
├── routers/                # כתובות ה-API
├── analytics/              # ניתוח נתונים וגרפים
├── utils/                  # חריגות, ולידציה ו-logging
├── data/                   # מסד הנתונים וקובצי דוגמה לייבוא
├── exports/                # קבצים שמיוצאים וגרפים
├── logs/                   # קובץ הלוג
├── requirements.txt
└── README.md
```

## טכנולוגיות וספריות

Python, FastAPI, Uvicorn, Pydantic, SQLite (sqlite3), Pandas, NumPy, Matplotlib, openpyxl.

## הוראות התקנה

1. התקנת Python 3.10 ומעלה.
2. בתיקיית הפרויקט:

```
py -m pip install -r requirements.txt
```

## הוראות הפעלה

```
py -m uvicorn main:app --reload
```

לאחר ההפעלה אפשר לפתוח את תיעוד ה-API ולנסות אותו ב-Swagger:
http://127.0.0.1:8000/docs

הטבלאות במסד הנתונים נוצרות אוטומטית בהפעלה הראשונה.

## ה-Endpoints המרכזיים

| קבוצה | Method | כתובת | פעולה |
|---|---|---|---|
| מוצרים | GET | /products | כל המוצרים |
| מוצרים | GET | /products/search | חיפוש, סינון ומיון |
| מוצרים | GET | /products/low-stock | מלאי נמוך |
| מוצרים | POST / PUT / DELETE | /products, /products/{id} | הוספה, עדכון, מחיקה |
| לקוחות | GET / POST / PUT / DELETE | /customers, /customers/{id} | ניהול לקוחות |
| לקוחות | GET | /customers/{id}/orders | ההזמנות של לקוח |
| הזמנות | POST | /orders | יצירת הזמנה |
| הזמנות | GET | /orders | הזמנות, עם סינון לפי סטטוס ותאריך |
| הזמנות | PATCH | /orders/{id}/status | עדכון סטטוס |
| הזמנות | POST | /orders/{id}/cancel | ביטול הזמנה |
| מלאי | POST | /inventory/{id}/add, /inventory/{id}/remove | הוספה והפחתה |
| מלאי | GET | /inventory, /inventory/transactions | מצב והיסטוריה |
| דוחות | GET | /reports/summary, /top-products, /monthly-sales, /categories, /low-stock | דוחות |
| דוחות | POST | /reports/charts | יצירת 3 גרפים |
| ייבוא | POST | /data/import/products, /data/import/customers | ייבוא מקבצים |
| ייצוא | POST | /data/export/products, /orders, /sales-reports | ייצוא קבצים |

## דוגמאות לבקשות API

**יצירת מוצר** (`POST /products`):

```json
{
  "name": "Pen",
  "category": "Office",
  "price": 2.5,
  "quantity": 100,
  "minimum_stock": 20
}
```

**יצירת לקוח** (`POST /customers`):

```json
{
  "full_name": "Dana Levi",
  "email": "dana@example.com",
  "phone": "050-1234567"
}
```

**יצירת הזמנה** (`POST /orders`). המחיר והסכום מחושבים בשרת:

```json
{
  "customer_id": 1,
  "items": [
    {"product_id": 1, "quantity": 2},
    {"product_id": 2, "quantity": 1}
  ]
}
```

**עדכון סטטוס** (`PATCH /orders/1/status`):

```json
{"status": "CONFIRMED"}
```

**הוספת מלאי** (`POST /inventory/1/add`):

```json
{"quantity": 50, "description": "New shipment"}
```

**סינון מוצרים** (`GET`):

```
/products/search?category=Office&min_price=1&max_price=50&sort_by=price
```

**ייבוא מוצרים** (`POST`): הקובץ צריך להיות בתיקייה `data`:

```
/data/import/products?file_name=products.csv
```

## החלטות תכנון

- **ביטול הזמנה:** מותר רק במצב PENDING או CONFIRMED. אחרי שההזמנה נשלחה (SHIPPED) אי אפשר לבטל. הזמנות DELIVERED ו-CANCELLED הן סופיות.
- **מחיקה:** מוצר או לקוח שיש להם הזמנות לא נמחקים (קוד 409).
- **מחיר:** מחיר ושם המוצר נשמרים בפריט ההזמנה, ושינוי מחיר עתידי לא משנה הזמנות קודמות.
- **מלאי:** כל שינוי כמות עובר דרך InventoryManager ונרשם בהיסטוריה. עדכון מוצר (PUT) לא משנה כמות.
- **Transaction:** יצירת הזמנה וביטולה הם פעולה אחת: אם שלב נכשל, הכול מתבטל.
- **מוצר שמופיע פעמיים בהזמנה:** הכמויות מתמזגות לשורה אחת.
- **ייבוא:** שורה פגומה בקובץ לא עוצרת את הייבוא, והיא מדווחת בתשובה.

## נושאים מתקדמים שבהם נעשה שימוש

Decorator (מדידת זמן ריצה), Regular Expressions (אימייל), Logging, Enum (סטטוסים וסוגי תנועות), Type Hints, Counter (מוצרים נמכרים), Comprehensions, Datetime.