# Flask CI Project — Jenkins Pipeline as Code

A simple Flask app with an automated CI pipeline defined in a Declarative `Jenkinsfile`.
Every push to GitHub triggers Jenkins to check out the code, install dependencies and run the tests.

## Project structure
```
flask-ci-project/
├── app.py            # Flask app with "/" and "/health" routes
├── test_app.py       # pytest tests
├── requirements.txt
├── Dockerfile
└── Jenkinsfile       # CI pipeline
```

## Pipeline stages
Checkout → Info → Install (venv + pip) → Test (pytest + JUnit report) → Build Image → Push Image

The Docker stages only run when the `RUN_DOCKER` parameter is checked ("Build with Parameters").
`post { always { cleanWs() } }` cleans the workspace after every build.

## Run locally
```bash
python3 -m venv venv && . venv/bin/activate
pip install -r requirements.txt
python -m pytest -v
python app.py        # http://localhost:5000
```

## Run with Docker
```bash
docker build -t flask-ci-project .
docker run -p 5000:5000 flask-ci-project
```

## Concepts used
Declarative pipeline, `checkout scm`, `sh`, `environment`, `parameters`, `options`,
`when`, `withCredentials`, `post` actions, `junit` test reports and `githubPush()` webhook triggers.
