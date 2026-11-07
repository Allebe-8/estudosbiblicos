from flask import Flask
app = Flask(__name__)
@app.route("/") #Obs.: / - toda vez que usa esse traço é para criar uma rota
def inicio():
    return "Uma rota"
if __name__ == "__main__":
    app.run(debug = True)