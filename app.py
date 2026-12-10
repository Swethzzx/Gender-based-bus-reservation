from flask import Flask, render_template, request, g
import sqlite3, random

app = Flask(__name__)
DATABASE = "database.db"

# --- DB Connection ---
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close_db(exception):
    db = g.pop("db", None)
    if db:
        db.close()

# --- DB Init ---
with app.app_context():
    db = get_db()
    db.execute("""
        CREATE TABLE IF NOT EXISTS bookings(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            route TEXT,
            name TEXT,
            gender TEXT,
            seat TEXT,
            status TEXT DEFAULT 'booked'
        )
    """)
    db.commit()

# --- Adjacent seats helper ---
def get_adjacent(seat_num):
    seat_num = int(seat_num)
    adj = []
    row = (seat_num - 1) // 4
    pos = (seat_num - 1) % 4
    if pos > 0: adj.append(row * 4 + pos)
    if pos < 3: adj.append(row * 4 + pos + 2)
    return [str(x) for x in adj]

# --- Routes ---
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/book', methods=['GET', 'POST'])
def book():
    db = get_db()
    if request.method == 'POST':
        route = request.form.get("bus_route", "default")
        seats_count = int(request.form.get('seats', 1))
        chosen_seats = request.form.getlist('seat')

        if len(chosen_seats) != seats_count:
            return f"❌ Please select exactly {seats_count} seats.", 400

        # Fetch booked seats
        booked = {}
        for r in db.execute("SELECT seat, gender, status FROM bookings WHERE route=?", (route,)):
            if r['status'] == "booked":
                booked[r['seat']] = (r['gender'] or "").capitalize()
            elif r['status'] == "blocked":
                booked[r['seat']] = "Blocked"

        passengers = []
        current_booking = {}
        for i in range(seats_count):
            name = request.form.get(f'name{i+1}')
            gender = request.form.get(f'gender{i+1}')
            if gender: gender = gender.capitalize()
            email = request.form.get(f'email{i+1}')
            seat = chosen_seats[i]
            current_booking[seat] = gender
            passengers.append({'name': name, 'gender': gender, 'seat': seat, 'email': email, 'ticket_no': random.randint(100000, 999999)})

        # Validate adjacency
        for seat, gender in current_booking.items():
            for adj in get_adjacent(seat):
                if adj in booked:
                    if gender=="Male" and booked[adj]=="Female":
                        return f"❌ Cannot book Seat {seat} for Male: adjacent to booked Female seat {adj}.",400
                    if gender=="Female" and booked[adj]=="Male":
                        return f"❌ Cannot book Seat {seat} for Female: adjacent to booked Male seat {adj}.",400

        # Insert bookings
        for p in passengers:
            db.execute("INSERT INTO bookings(route,name,gender,seat,status) VALUES(?,?,?,?,?)",
                       (route,p['name'],p['gender'],p['seat'],'booked'))
        db.commit()

        ticket = {
            'bus_route': route,
            'bus_type': request.form.get("bus_type",""),
            'boarding_point': request.form.get("boarding_point",""),
            'dropping_point': request.form.get("dropping_point",""),
            'journey_date': request.form.get("journey_date",""),
            'passengers': passengers
        }
        return render_template("ticket.html", ticket=ticket)

    # GET request
    route = request.args.get("bus_route", "default")
    num = int(request.args.get('seats', 1))
    booked = {}
    for r in db.execute("SELECT seat, gender, status FROM bookings WHERE route=?", (route,)):
        if r['status']=="booked":
            booked[str(r['seat'])]=(r['gender'] or "").capitalize()
        elif r['status']=="blocked":
            booked[str(r['seat'])]="Blocked"
    return render_template("book.html", num=num, seats=list(range(1,21)), booked=booked, route=route)

@app.route('/admin')
def admin():
    db = get_db()
    rows = db.execute("SELECT * FROM bookings").fetchall()
    return render_template("admin.html", rows=rows)

if __name__=='__main__':
    app.run(debug=True)

