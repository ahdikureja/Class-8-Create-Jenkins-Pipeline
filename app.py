from flask import Flask, jsonify

app = Flask(__name__)


@app.route("/")
def home():
    return "Hello from the Ahmed's CI Pipeline!"


@app.route("/health")
def health():
    return jsonify(status="ok")


if __name__ == "__main__":
    # 0.0.0.0 so the app is reachable from outside a Docker container
    app.run(host="0.0.0.0", port=5000)
