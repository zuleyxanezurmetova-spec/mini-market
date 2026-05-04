import json
import os
import time
from datetime import datetime

# Fayl adları
USERS_FILE = "users.json"
PRODUCTS_FILE = "products.json"

def load_json(filename, default):
    if not os.path.exists(filename):
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(default, f, indent=4)
        return default
    with open(filename, "r", encoding="utf-8") as f:
        return json.load(f)

def save_json(filename, data):
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)

def log_event(username, message):
    log_file = f"history_{username}.log"
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(log_file, "a", encoding="utf-8") as f:
        f.write(f"[{timestamp}] {message}\n")

# Default məhsullar
default_products = {
    "Geyimlər": [
        {"id": 1, "name": "T-Shirt", "price": 12.50},
        {"id": 2, "name": "Hoodie", "price": 45.00},
        {"id": 3, "name": "Jeans", "price": 60.00}
    ],
    "Elektronika": [
        {"id": 1, "name": "Qulaqlıq", "price": 35.00},
        {"id": 2, "name": "Powerbank", "price": 25.00}
    ]
}

# Proqram başladıqda dataları yüklə
users = load_json(USERS_FILE, [{"username": "zuleyxa", "password": "1357", "balance": 100.0, "failed_attempts": 0, "lock_until": None}])
products = load_json(PRODUCTS_FILE, default_products)

current_user = None

def login():
    global current_user
    while True:
        username = input("İstifadəçi adı: ")
        user = next((u for u in users if u["username"] == username), None)
        
        if not user:
            print("İstifadəçi tapılmadı.")
            continue

        # Cooldown yoxlanışı
        if user["lock_until"] and time.time() < user["lock_until"]:
            remaining = int(user["lock_until"] - time.time())
            print(f"Hesab bloklanıb. Gözləyin: {remaining} saniyə")
            time.sleep(1)
            continue

        password = input("Parol: ")
        if user["password"] == password:
            user["failed_attempts"] = 0
            user["lock_until"] = None
            save_json(USERS_FILE, users)
            current_user = user
            log_event(username, "LOGIN_SUCCESS")
            print(f"Xoş gəldiniz, {username}!")
            return True
        else:
            user["failed_attempts"] += 1
            log_event(username, "LOGIN_FAIL (wrong password)")
            if user["failed_attempts"] >= 3:
                user["lock_until"] = time.time() + 10
                user["failed_attempts"] = 0
                print("3 dəfə səhv! 10 saniyə gözləyin.")
            else:
                print(f"Səhv parol! Cəhd: {user['failed_attempts']}/3")
            save_json(USERS_FILE, users)

def show_menu():
    print("\n--- ƏSAS MENYU ---")
    print("1) Kateqoriyalar\n2) Səbətim\n3) Favoritlərim\n4) Tarixçə\n5) Settings\n6) Balans\n0) Çıxış")
    return input("Seçim edin: ")

def main_app():
    username = current_user["username"]
    basket_file = f"basket_{username}.json"
    fav_file = f"favorites_{username}.json"
    purchases_file = f"purchases_{username}.json"

    while True:
        choice = show_menu()
        
        if choice == "1":
            # Kateqoriyalar
            cats = list(products.keys())
            for i, cat in enumerate(cats, 1):
                print(f"{i}. {cat}")
            c_idx = int(input("Kateqoriya seçin (rəqəm): ")) - 1
            selected_cat = cats[c_idx]
            
            for p in products[selected_cat]:
                print(f"ID: {p['id']} | {p['name']} - {p['price']} AZN")
            
            p_id = int(input("Məhsul ID daxil et: "))
            item = next((p for p in products[selected_cat] if p["id"] == p_id), None)
            
            if item:
                qty = int(input("Miqdar: "))
                if qty <= 0: continue
                action = input("B (Səbət), F (Favorit), X (Geri): ").upper()
                
                if action == "B":
                    basket = load_json(basket_file, [])
                    basket.append({"category": selected_cat, "product": item["name"], "unit": item["price"], "qty": qty, "line_total": item["price"]*qty})
                    save_json(basket_file, basket)
                    log_event(username, f"BASKET_ADD ({item['name']} x{qty})")
                elif action == "F":
                    favs = load_json(fav_file, [])
                    favs.append({"category": selected_cat, "name": item["name"], "price": item["price"]})
                    save_json(fav_file, favs)
                    log_event(username, f"FAVORITE_ADD ({item['name']})")

        elif choice == "2":
            # Səbət menyusu
            basket = load_json(basket_file, [])
            total = sum(i["line_total"] for i in basket)
            for i, item in enumerate(basket):
                print(f"{i}. {item['product']} x{item['qty']} = {item['line_total']} AZN")
            print(f"Ümumi: {total} AZN")
            
            cmd = input("Komanda (list, clear, checkout, back): ")
            if cmd == "checkout":
                if current_user["balance"] >= total:
                    current_user["balance"] -= total
                    purchases = load_json(purchases_file, [])
                    purchases.append({"ts": str(datetime.now()), "items": basket, "total": total})
                    save_json(purchases_file, purchases)
                    save_json(basket_file, [])
                    save_json(USERS_FILE, users)
                    log_event(username, f"CHECKOUT_SUCCESS total={total}")
                    print("Alış uğurla başa çatdı!")
                else:
                    log_event(username, "CHECKOUT_FAIL (insufficient balance)")
                    print("Balans kifayət deyil!")
            elif cmd == "clear":
                save_json(basket_file, [])

        elif choice == "6":
            print(f"Balansınız: {current_user['balance']} AZN")
        elif choice == "0":
            break

if login():
    main_app()