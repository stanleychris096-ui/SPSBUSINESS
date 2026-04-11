import os
from datetime import datetime, date
from functools import wraps

from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import func

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DB_PATH = os.path.join(BASE_DIR, 'sps.db')

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'change-this-secret-key')
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', f'sqlite:///{DB_PATH}')
if app.config['SQLALCHEMY_DATABASE_URI'].startswith('postgres://'):
    app.config['SQLALCHEMY_DATABASE_URI'] = app.config['SQLALCHEMY_DATABASE_URI'].replace('postgres://', 'postgresql://', 1)
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)


class Customer(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    contact_name = db.Column(db.String(200))
    phone = db.Column(db.String(50))
    email = db.Column(db.String(200))
    address = db.Column(db.String(300))
    wave_customer_id = db.Column(db.String(100))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Employee(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    employee_code = db.Column(db.String(50), unique=True)
    first_name = db.Column(db.String(100), nullable=False)
    last_name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(50))
    email = db.Column(db.String(200))
    pay_type = db.Column(db.String(50), default='Hourly')
    hourly_rate = db.Column(db.Float, default=0.0)
    active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"


class Job(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    job_number = db.Column(db.String(100), unique=True, nullable=False)
    customer_id = db.Column(db.Integer, db.ForeignKey('customer.id'), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    site_address = db.Column(db.String(300))
    status = db.Column(db.String(50), default='Open')
    contract_amount = db.Column(db.Float, default=0.0)
    wave_estimate_number = db.Column(db.String(100))
    wave_invoice_number = db.Column(db.String(100))
    start_date = db.Column(db.Date)
    end_date = db.Column(db.Date)
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    customer = db.relationship('Customer', backref=db.backref('jobs', lazy=True))


class JobAssignment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    job_id = db.Column(db.Integer, db.ForeignKey('job.id'), nullable=False)
    employee_id = db.Column(db.Integer, db.ForeignKey('employee.id'), nullable=False)
    role = db.Column(db.String(100))
    assigned_on = db.Column(db.Date, default=date.today)

    job = db.relationship('Job', backref=db.backref('assignments', lazy=True, cascade='all, delete-orphan'))
    employee = db.relationship('Employee', backref=db.backref('assignments', lazy=True, cascade='all, delete-orphan'))


class Timesheet(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    work_date = db.Column(db.Date, nullable=False, default=date.today)
    employee_id = db.Column(db.Integer, db.ForeignKey('employee.id'), nullable=False)
    job_id = db.Column(db.Integer, db.ForeignKey('job.id'), nullable=False)
    hours = db.Column(db.Float, nullable=False, default=0.0)
    cash_paid = db.Column(db.Boolean, default=False)
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    employee = db.relationship('Employee', backref=db.backref('timesheets', lazy=True, cascade='all, delete-orphan'))
    job = db.relationship('Job', backref=db.backref('timesheets', lazy=True, cascade='all, delete-orphan'))


class WorkOrder(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    work_order_number = db.Column(db.String(100), unique=True, nullable=False)
    job_id = db.Column(db.Integer, db.ForeignKey('job.id'), nullable=False)
    description = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(50), default='Open')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    job = db.relationship('Job', backref=db.backref('work_orders', lazy=True, cascade='all, delete-orphan'))


class PurchaseOrder(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    po_number = db.Column(db.String(100), unique=True, nullable=False)
    job_id = db.Column(db.Integer, db.ForeignKey('job.id'))
    vendor = db.Column(db.String(200), nullable=False)
    amount = db.Column(db.Float, default=0.0)
    status = db.Column(db.String(50), default='Open')
    wave_reference = db.Column(db.String(100))
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    job = db.relationship('Job', backref=db.backref('purchase_orders', lazy=True, cascade='all, delete-orphan'))


class Expense(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    expense_date = db.Column(db.Date, nullable=False, default=date.today)
    job_id = db.Column(db.Integer, db.ForeignKey('job.id'))
    category = db.Column(db.String(100), nullable=False)
    vendor = db.Column(db.String(200))
    amount = db.Column(db.Float, nullable=False, default=0.0)
    payment_method = db.Column(db.String(50), default='Card')
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    job = db.relationship('Job', backref=db.backref('expenses', lazy=True, cascade='all, delete-orphan'))


class CashPayment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    payment_date = db.Column(db.Date, nullable=False, default=date.today)
    employee_id = db.Column(db.Integer, db.ForeignKey('employee.id'), nullable=False)
    job_id = db.Column(db.Integer, db.ForeignKey('job.id'))
    timesheet_id = db.Column(db.Integer, db.ForeignKey('timesheet.id'))
    amount = db.Column(db.Float, nullable=False, default=0.0)
    envelope_number = db.Column(db.String(100))
    witness_name = db.Column(db.String(200))
    signed_receipt = db.Column(db.Boolean, default=False)
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    employee = db.relationship('Employee', backref=db.backref('cash_payments', lazy=True, cascade='all, delete-orphan'))
    job = db.relationship('Job', backref=db.backref('cash_payments', lazy=True, cascade='all, delete-orphan'))
    timesheet = db.relationship('Timesheet', backref=db.backref('cash_payments', lazy=True, cascade='all, delete-orphan'))


class BackupLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    file_name = db.Column(db.String(255), nullable=False)
    notes = db.Column(db.String(255))


def init_db():
    with app.app_context():
        db.create_all()
        seed_admin_note = os.environ.get('SEED_SAMPLE_DATA', 'true').lower() == 'true'
        if seed_admin_note and Customer.query.count() == 0:
            c = Customer(name='Sample Customer', contact_name='Christopher Stanley', phone='765-283-4899', email='cstanley@stanleyparkingsolutionsllc.com', address='Eaton, Indiana')
            db.session.add(c)
            e = Employee(employee_code='EMP-001', first_name='Chris', last_name='Stanley', hourly_rate=25.00, email='cstanley@stanleyparkingsolutionsllc.com')
            db.session.add(e)
            db.session.flush()
            j = Job(job_number='JOB-1001', customer_id=c.id, title='Sample Driveway Install', site_address='16704 N Fort Wayne Ave, Eaton, IN', contract_amount=8500, wave_estimate_number='EST-1001', wave_invoice_number='INV-1001', status='Open', start_date=date.today())
            db.session.add(j)
            db.session.flush()
            db.session.add(JobAssignment(job_id=j.id, employee_id=e.id, role='Owner'))
            db.session.add(Timesheet(work_date=date.today(), employee_id=e.id, job_id=j.id, hours=8, notes='Initial sample entry'))
            db.session.add(PurchaseOrder(po_number='PO-1001', job_id=j.id, vendor='ABC Materials', amount=1200, status='Approved', wave_reference='BILL-1001'))
            db.session.add(Expense(expense_date=date.today(), job_id=j.id, category='Fuel', vendor='Local Fuel', amount=45.50, payment_method='Card'))
            db.session.add(WorkOrder(work_order_number='WO-1001', job_id=j.id, description='Base prep and asphalt placement', status='Open'))
            db.session.add(CashPayment(payment_date=date.today(), employee_id=e.id, job_id=j.id, amount=200, envelope_number='ENV-1', witness_name='Office', signed_receipt=True, notes='Sample cash draw'))
            db.session.commit()


def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if not session.get('logged_in'):
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return wrapper


def admin_username():
    return os.environ.get('ADMIN_USERNAME', 'CSTANLEY')


def admin_password():
    return os.environ.get('ADMIN_PASSWORD', 'ASPHALT')


def next_number(prefix, column, model):
    last = db.session.query(model).order_by(model.id.desc()).first()
    if last and getattr(last, column):
        raw = getattr(last, column)
        try:
            n = int(raw.split('-')[-1]) + 1
        except Exception:
            n = last.id + 1
    else:
        n = 1001
    return f'{prefix}-{n}'


def job_costs(job):
    labor = sum((t.hours or 0) * (t.employee.hourly_rate or 0) for t in job.timesheets)
    po_total = sum(po.amount or 0 for po in job.purchase_orders)
    expense_total = sum(ex.amount or 0 for ex in job.expenses)
    cash_total = sum(cp.amount or 0 for cp in job.cash_payments)
    total_cost = labor + po_total + expense_total + cash_total
    contract = job.contract_amount or 0
    profit = contract - total_cost
    return {
        'labor': labor,
        'po_total': po_total,
        'expense_total': expense_total,
        'cash_total': cash_total,
        'total_cost': total_cost,
        'profit': profit,
    }


@app.route('/health')
def health():
    return {'status': 'ok'}, 200


@app.route('/')
def home():
    if session.get('logged_in'):
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        if username == admin_username() and password == admin_password():
            session['logged_in'] = True
            session['username'] = username
            flash('Logged in successfully.', 'success')
            return redirect(url_for('dashboard'))
        flash('Invalid login.', 'danger')
    return render_template('login.html')


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))


@app.route('/dashboard')
@login_required
def dashboard():
    jobs = Job.query.order_by(Job.created_at.desc()).all()
    employees = Employee.query.count()
    customers = Customer.query.count()
    open_jobs = Job.query.filter(Job.status != 'Closed').count()
    total_contract = sum(j.contract_amount or 0 for j in jobs)
    total_cost = sum(job_costs(j)['total_cost'] for j in jobs)
    total_profit = total_contract - total_cost
    recent_timesheets = Timesheet.query.order_by(Timesheet.created_at.desc()).limit(10).all()
    return render_template('dashboard.html', jobs=jobs, employees=employees, customers=customers, open_jobs=open_jobs,
                           total_contract=total_contract, total_cost=total_cost, total_profit=total_profit,
                           recent_timesheets=recent_timesheets, job_costs=job_costs)


@app.route('/customers', methods=['GET', 'POST'])
@login_required
def customers():
    if request.method == 'POST':
        customer = Customer(
            name=request.form['name'],
            contact_name=request.form.get('contact_name'),
            phone=request.form.get('phone'),
            email=request.form.get('email'),
            address=request.form.get('address'),
            wave_customer_id=request.form.get('wave_customer_id'),
        )
        db.session.add(customer)
        db.session.commit()
        flash('Customer added.', 'success')
        return redirect(url_for('customers'))
    return render_template('customers.html', customers=Customer.query.order_by(Customer.name.asc()).all())


@app.route('/employees', methods=['GET', 'POST'])
@login_required
def employees():
    if request.method == 'POST':
        employee = Employee(
            employee_code=request.form.get('employee_code') or next_number('EMP', 'employee_code', Employee),
            first_name=request.form['first_name'],
            last_name=request.form['last_name'],
            phone=request.form.get('phone'),
            email=request.form.get('email'),
            pay_type=request.form.get('pay_type') or 'Hourly',
            hourly_rate=float(request.form.get('hourly_rate') or 0),
            active=True,
        )
        db.session.add(employee)
        db.session.commit()
        flash('Employee added.', 'success')
        return redirect(url_for('employees'))
    return render_template('employees.html', employees=Employee.query.order_by(Employee.last_name.asc()).all())


@app.route('/jobs', methods=['GET', 'POST'])
@login_required
def jobs():
    if request.method == 'POST':
        job = Job(
            job_number=request.form.get('job_number') or next_number('JOB', 'job_number', Job),
            customer_id=int(request.form['customer_id']),
            title=request.form['title'],
            site_address=request.form.get('site_address'),
            status=request.form.get('status') or 'Open',
            contract_amount=float(request.form.get('contract_amount') or 0),
            wave_estimate_number=request.form.get('wave_estimate_number'),
            wave_invoice_number=request.form.get('wave_invoice_number'),
            start_date=datetime.strptime(request.form['start_date'], '%Y-%m-%d').date() if request.form.get('start_date') else None,
            end_date=datetime.strptime(request.form['end_date'], '%Y-%m-%d').date() if request.form.get('end_date') else None,
            notes=request.form.get('notes'),
        )
        db.session.add(job)
        db.session.commit()
        flash('Job added.', 'success')
        return redirect(url_for('jobs'))
    return render_template('jobs.html', jobs=Job.query.order_by(Job.created_at.desc()).all(), customers=Customer.query.order_by(Customer.name.asc()).all(), job_costs=job_costs)


@app.route('/assignments', methods=['GET', 'POST'])
@login_required
def assignments():
    if request.method == 'POST':
        assignment = JobAssignment(
            job_id=int(request.form['job_id']),
            employee_id=int(request.form['employee_id']),
            role=request.form.get('role'),
            assigned_on=datetime.strptime(request.form['assigned_on'], '%Y-%m-%d').date() if request.form.get('assigned_on') else date.today(),
        )
        db.session.add(assignment)
        db.session.commit()
        flash('Assignment added.', 'success')
        return redirect(url_for('assignments'))
    return render_template('assignments.html', assignments=JobAssignment.query.order_by(JobAssignment.id.desc()).all(), jobs=Job.query.order_by(Job.job_number.asc()).all(), employees=Employee.query.order_by(Employee.last_name.asc()).all())


@app.route('/timesheets', methods=['GET', 'POST'])
@login_required
def timesheets():
    if request.method == 'POST':
        entry = Timesheet(
            work_date=datetime.strptime(request.form['work_date'], '%Y-%m-%d').date(),
            employee_id=int(request.form['employee_id']),
            job_id=int(request.form['job_id']),
            hours=float(request.form.get('hours') or 0),
            cash_paid=bool(request.form.get('cash_paid')),
            notes=request.form.get('notes'),
        )
        db.session.add(entry)
        db.session.commit()
        flash('Timesheet saved.', 'success')
        return redirect(url_for('timesheets'))
    return render_template('timesheets.html', timesheets=Timesheet.query.order_by(Timesheet.work_date.desc()).all(), jobs=Job.query.order_by(Job.job_number.asc()).all(), employees=Employee.query.order_by(Employee.last_name.asc()).all())


@app.route('/work-orders', methods=['GET', 'POST'])
@login_required
def work_orders():
    if request.method == 'POST':
        wo = WorkOrder(
            work_order_number=request.form.get('work_order_number') or next_number('WO', 'work_order_number', WorkOrder),
            job_id=int(request.form['job_id']),
            description=request.form['description'],
            status=request.form.get('status') or 'Open',
        )
        db.session.add(wo)
        db.session.commit()
        flash('Work order added.', 'success')
        return redirect(url_for('work_orders'))
    return render_template('work_orders.html', work_orders=WorkOrder.query.order_by(WorkOrder.created_at.desc()).all(), jobs=Job.query.order_by(Job.job_number.asc()).all())


@app.route('/purchase-orders', methods=['GET', 'POST'])
@login_required
def purchase_orders():
    if request.method == 'POST':
        po = PurchaseOrder(
            po_number=request.form.get('po_number') or next_number('PO', 'po_number', PurchaseOrder),
            job_id=int(request.form['job_id']) if request.form.get('job_id') else None,
            vendor=request.form['vendor'],
            amount=float(request.form.get('amount') or 0),
            status=request.form.get('status') or 'Open',
            wave_reference=request.form.get('wave_reference'),
            notes=request.form.get('notes'),
        )
        db.session.add(po)
        db.session.commit()
        flash('Purchase order added.', 'success')
        return redirect(url_for('purchase_orders'))
    return render_template('purchase_orders.html', purchase_orders=PurchaseOrder.query.order_by(PurchaseOrder.created_at.desc()).all(), jobs=Job.query.order_by(Job.job_number.asc()).all())


@app.route('/expenses', methods=['GET', 'POST'])
@login_required
def expenses():
    if request.method == 'POST':
        exp = Expense(
            expense_date=datetime.strptime(request.form['expense_date'], '%Y-%m-%d').date(),
            job_id=int(request.form['job_id']) if request.form.get('job_id') else None,
            category=request.form['category'],
            vendor=request.form.get('vendor'),
            amount=float(request.form.get('amount') or 0),
            payment_method=request.form.get('payment_method'),
            notes=request.form.get('notes'),
        )
        db.session.add(exp)
        db.session.commit()
        flash('Expense saved.', 'success')
        return redirect(url_for('expenses'))
    return render_template('expenses.html', expenses=Expense.query.order_by(Expense.expense_date.desc()).all(), jobs=Job.query.order_by(Job.job_number.asc()).all())


@app.route('/cash-payments', methods=['GET', 'POST'])
@login_required
def cash_payments():
    if request.method == 'POST':
        cp = CashPayment(
            payment_date=datetime.strptime(request.form['payment_date'], '%Y-%m-%d').date(),
            employee_id=int(request.form['employee_id']),
            job_id=int(request.form['job_id']) if request.form.get('job_id') else None,
            timesheet_id=int(request.form['timesheet_id']) if request.form.get('timesheet_id') else None,
            amount=float(request.form.get('amount') or 0),
            envelope_number=request.form.get('envelope_number'),
            witness_name=request.form.get('witness_name'),
            signed_receipt=bool(request.form.get('signed_receipt')),
            notes=request.form.get('notes'),
        )
        db.session.add(cp)
        db.session.commit()
        flash('Cash payment logged.', 'success')
        return redirect(url_for('cash_payments'))
    return render_template('cash_payments.html', cash_payments=CashPayment.query.order_by(CashPayment.payment_date.desc()).all(), jobs=Job.query.order_by(Job.job_number.asc()).all(), employees=Employee.query.order_by(Employee.last_name.asc()).all(), timesheets=Timesheet.query.order_by(Timesheet.work_date.desc()).limit(100).all())


@app.route('/reports/job-costing')
@login_required
def report_job_costing():
    jobs = Job.query.order_by(Job.job_number.asc()).all()
    rows = [(job, job_costs(job)) for job in jobs]
    return render_template('job_costing.html', rows=rows)


@app.route('/setup')
def setup():
    init_db()
    return 'Database initialized successfully.'


with app.app_context():
    db.create_all()


if __name__ == '__main__':
    init_db()
    port = int(os.environ.get('PORT', 8080))
    app.run(host='0.0.0.0', port=port)
import sqlite3
import os

DATABASE = "database.db"

def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn
@app.route("/setup")
def setup():
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS employees (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS jobs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT
    )
    """)

    conn.commit()
    conn.close()

    return "Database setup complete"
