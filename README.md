# Projekt E-commerce

## 1. Opis projektu

Prosta aplikacja wielokontenerowa z użyciem Docker Compose do kupowania i zamawiania produktów z widocznej listy. Po przyciśnieciu guzika ,,Kup" zamówienie trafia do kolejki RabbitMQ, po czym dzięki workerowi przesłane zadanie zostaje wykonane, a dane trafiają do bazy PostgreSQL i zostają wyświetlone.

**Narzędzia:**
- Frontend: Nginx (reverse proxy)
- Backend: Python/Django lub Node.js
- Baza danych: PostgreSQL
- Cache: Redis
- Kolejka: RabbitMQ

---

## 2. Diagram architektury

```mermaid
graph LR
    Client((Przeglądarka)) -->|http://localhost:80| Nginx[Nginx Reverse Proxy]
    
    subgraph "frontend"
        Nginx -->|/api/| Backend[Backend Flask API]
    end
    
    subgraph "backend (sieć wewnętrzna)"
        Backend <-->|Baza danych| DB[(PostgreSQL)]
        Backend <-->|Cache produktów| Redis[(Redis)]
        Backend -->|Publikuj zamówienie| RabbitMQ[RabbitMQ]
        RabbitMQ --> |Odebranie komunikatu|  Worker[worker]
        Worker -->|Aktualizacja danych| DB
    end

```

---

## 3. Wymagania

- **Docker** (Docker Engine / Docker Desktop)
- **Docker Compose**
- **Git** (Do sklonowania repozytorium.)

---

## 4. Instrukcja uruchomienia

### 4.1 Klonowanie repozytorium
```bash
git clone https://github.com/malzab/ecommerce-docker.git
cd ecommerce-docker
```

### 4.2 Uruchomienie aplikacji
```bash
docker compose up -d --build
```
Sprawdzenie statusu kontenerów:
```bash
docker compose ps
```
Po uruchomieniu sklep jest dostępny pod adresem: `http://localhost:80`.

### 4.3 Uruchamianie profili dodatkowych

**Profil `debug` (Adminer):**
  ```bash
  docker compose --profile debug up -d
  ```
  Dostępny pod adresem `http://localhost:8080` (System: `PostgreSQL`, Serwer: `db`, Baza/Użytkownik/Hasło zgodnie z `.env`).

**Profil `monitoring` (Prometheus + Grafana):**
  ```bash
  docker compose --profile monitoring up -d
  ```
  - Prometheus: `http://localhost:9090`
  - Grafana: `http://localhost:3000` (domyślne logowanie: `admin` / `admin`, adres źródła danych Prometheus: `http://prometheus:9090`).

### 4.4 Zatrzymywanie aplikacji
```bash
# Zatrzymanie kontenerów bez usunięcia wolumenów
docker compose down

# Zatrzymanie kontenerów z usunięciem wolumenów
docker compose down -v
```

---

## 5. Dostępne endpointy

| Metoda | Endpoint | Opis |
| :--- | :--- | :--- |
| `GET` | `/` | Strona główna sklepu (frontend Nginx). |
| `GET` | `/api/products` | Pobiera listę produktów (z bazy PostgreSQL). |
| `POST` | `/api/products` | Dodaje nowy produkt. |
| `GET` | `/api/orders` | Pobiera listę złożonych zamówień. |
| `POST` | `/api/orders` | Tworzy nowe zamówienie i wysyła je do kolejki RabbitMQ. |

---

## 6. Zmienne środowiskowe

Wszystkie zmienne zdefiniowane w pliku `.env` w głównym katalogu projektu:

| Zmienna | Opis | Wartość|
| :--- | :--- | :--- |
| `DB_NAME` | Nazwa bazy danych PostgreSQL | `ecommerce` |
| `DB_USER` | Nazwa użytkownika bazy danych | `postgres`|
| `DB_PASSWORD` | Hasło użytkownika bazy danych | `pomarancza` |
| `RABBITMQ_USER` | Login do kolejki RabbitMQ | `user` |
| `RABBITMQ_PASS` | Hasło do kolejki RabbitMQ | `krolik` |