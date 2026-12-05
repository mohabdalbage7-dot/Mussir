from flask import Flask, render_template, request
from ortools.linear_solver import pywraplp

# template_folder='.' عشان index.html يبقى جنب app.py (أسهل في الرفع من الموبايل)
app = Flask(__name__, template_folder='.')

def solve_optimization(assets, locations, costs_matrix):
    solver = pywraplp.Solver.CreateSolver('SCIP')
    if not solver:
        return None

    n = len(assets)
    x = {}
    for i in range(n):
        for j in range(n):
            x[i, j] = solver.IntVar(0, 1, f'x_{i}_{j}')

    for i in range(n):
        solver.Add(sum(x[i, j] for j in range(n)) == 1)
    for j in range(n):
        solver.Add(sum(x[i, j] for i in range(n)) == 1)

    objective = solver.Objective()
    for i in range(n):
        for j in range(n):
            objective.SetCoefficient(x[i, j], costs_matrix[i][j])
    objective.SetMinimization()

    status = solver.Solve()

    if status == pywraplp.Solver.OPTIMAL:
        assignments = []
        total_cost = 0
        for i in range(n):
            for j in range(n):
                if x[i, j].solution_value() > 0.5:
                    assignments.append({"asset": assets[i], "location": locations[j], "cost": costs_matrix[i][j]})
                    total_cost += costs_matrix[i][j]

        # المقارنة: التوزيع بالترتيب (معدة 1 -> موقع 1، وهكذا)
        naive = sum(costs_matrix[i][i] for i in range(n))
        savings = max(0, naive - total_cost)

        return {"assignments": assignments, "total_cost": total_cost, "savings": savings}
    return None

@app.route('/', methods=['GET', 'POST'])
def index():
    result = None
    error = None

    if request.method == 'POST':
        try:
            assets = [a.strip() for a in request.form['assets'].split(',') if a.strip()]
            locations = [l.strip() for l in request.form['locations'].split(',') if l.strip()]
            costs_raw = request.form['costs'].strip().split('\n')

            costs_matrix = []
            for line in costs_raw:
                if line.strip():
                    costs_matrix.append([int(v) for v in line.split()])

            if len(assets) != len(locations) or len(costs_matrix) != len(assets) \
                    or any(len(r) != len(locations) for r in costs_matrix):
                error = "خطأ: يجب أن يكون عدد المعدات = عدد المواقع، وكل سطر في التكلفة يمثل معدة واحدة بعدد أرقام = عدد المواقع."
            else:
                result = solve_optimization(assets, locations, costs_matrix)
                if not result:
                    error = "لم يتم إيجاد حل (تأكد من صحة البيانات)."
        except Exception as e:
            error = f"خطأ في البيانات: تأكد من إدخال الأرقام بشكل صحيح. ({str(e)})"

    return render_template('index.html', result=result, error=error)

if __name__ == '__main__':
    app.run(debug=False)
