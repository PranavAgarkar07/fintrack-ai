import pandas as pd

def parse_csv(file):
    df = pd.read_csv(file)
    df.columns = [c.strip() for c in df.columns]
    transactions = []

    for _, row in df.iterrows():
        desc = str(row.get('Description', '')).strip()
        amount = float(row.get('Amount', 0))
        date = row.get('Date')
        transactions.append({
            "description": desc,
            "amount": amount,
            "date": date,
            "category": auto_categorize(desc)
        })
    return transactions

def auto_categorize(desc):
    categories = {
        'ZOMATO': 'Food',
        'SWIGGY': 'Food',
        'UBER': 'Travel',
        'PAYTM': 'Payments',
        'AMAZON': 'Shopping'
    }
    for k, v in categories.items():
        if k in desc.upper():
            return v
    return "Other"
