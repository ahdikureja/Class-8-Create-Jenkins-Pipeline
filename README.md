# Class 8 – Create a Jenkins CI Pipeline

An automated **CI pipeline for a Python Flask app**, written as code in a Declarative `Jenkinsfile`.
Every `git push` to this repository triggers Jenkins (running on AWS EC2) to check out the code,
install dependencies and run the tests automatically.

> Built as the final hands-on project for **Class 8: Creating Jenkins file for CI Pipelines**
> (IT & Japanese Language Course by Plus W, supported by AOTS and OEC).

---

## How it works

```mermaid
flowchart LR
    A[Developer<br/>git push] --> B[GitHub<br/>repository]
    B -- webhook --> C[Jenkins on<br/>AWS EC2]
    C --> D[Checkout] --> E[Info] --> F[Install] --> G[Test]
    G -. optional .-> H[Build Image] -.-> I[Push Image]
    G --> J[Post: test report<br/>+ clean workspace]
```

1. I push a change to GitHub.
2. GitHub sends a **webhook** to Jenkins.
3. Jenkins reads the `Jenkinsfile` from the repo (*Pipeline script from SCM*) and runs every stage.
4. Test results are published in Jenkins and the workspace is cleaned after each build.

---

## Repository structure

```
Class-8-Create-Jenkins-Pipeline/
├── app.py            # Flask app with "/" and "/health" routes
├── test_app.py       # pytest tests for both routes
├── requirements.txt  # Flask + pytest (pinned versions)
├── Dockerfile        # Container image for the app
├── Jenkinsfile       # The CI pipeline (Pipeline as Code)
└── README.md
```

---

## The pipeline (`Jenkinsfile`)

| Stage | What it does |
|---|---|
| **Checkout** | Pulls the latest code from GitHub with `checkout scm` |
| **Info** | Prints the app name, build number and Python version |
| **Install** | Creates a Python virtual environment and runs `pip install -r requirements.txt` |
| **Test** | Runs `pytest` and publishes the JUnit test report in Jenkins |
| **Build Image** | *(optional)* Builds the Docker image tagged with the build number and `latest` |
| **Push Image** | *(optional)* Logs in with Jenkins credentials and pushes the image to Docker Hub |
| **Post actions** | Prints a success/failure message and cleans the workspace with `cleanWs()` |

**Jenkins features used:** Declarative pipeline, `agent`, `stages`/`steps`, `sh`, `environment`
variables, `parameters` (`RUN_DOCKER`), `options` (timeout, no concurrent builds, build history limit),
`when` conditions, `withCredentials`, `post` actions, `junit` reports and the `githubPush()` trigger.

The Docker stages only run when **Build with Parameters → RUN_DOCKER** is ticked, so normal
push-triggered builds just check out, install and test.

---

## What I did, step by step

### 1. Created the app and pushed it to GitHub
- Wrote a small Flask app (`app.py`) with two routes and two pytest tests (`test_app.py`).
- Tested it locally: **2 passed**.
- Created this public repository and uploaded the project files.

### 2. Launched an AWS EC2 server for Jenkins
- **OS:** Ubuntu Server 24.04 LTS
- **Storage:** 20 GiB
- **Security group inbound rules:**
  - Port **22** (SSH), so I can connect from my MacBook terminal
  - Port **8080** (Jenkins), so I can use the web UI and GitHub can reach the webhook
- Connected from my Mac:
  ```bash
  chmod 400 jenkins2.pem
  ssh -i jenkins2.pem ubuntu@<EC2-PUBLIC-IP>
  ```

### 3. Installed Python and Jenkins on the server
```bash
# Python (needed by the pipeline)
sudo apt update && sudo apt install -y python3 python3-venv python3-pip

# Jenkins repository (current signing key, the old 2023 key expired in March 2026)
sudo mkdir -p /etc/apt/keyrings
sudo wget -O /etc/apt/keyrings/jenkins-keyring.asc https://pkg.jenkins.io/debian/jenkins.io-2026.key
echo "deb [signed-by=/etc/apt/keyrings/jenkins-keyring.asc] https://pkg.jenkins.io/debian binary/" \
  | sudo tee /etc/apt/sources.list.d/jenkins.list > /dev/null

# Java 21 + Jenkins
sudo apt update
sudo apt install -y fontconfig openjdk-21-jre
sudo apt install -y jenkins
sudo systemctl enable --now jenkins

# First-login password
sudo cat /var/lib/jenkins/secrets/initialAdminPassword
```
Then I opened `http://<EC2-PUBLIC-IP>:8080`, installed the suggested plugins, created an admin
user and made sure the **Workspace Cleanup** plugin was installed (needed for `cleanWs()`).

### 4. Fixed the offline Jenkins node
The first build was stuck on *"Waiting for next available executor"*. The **Built-In Node** was
offline because free temp space (about 948 MiB) was below Jenkins' default 1 GiB limit.

**Fix:** *Manage Jenkins → Nodes → Configure Monitors →* lowered the **Free Temp Space** threshold
to `200MiB`, then clicked **Bring this node back online**.

I also added 2 GB of swap so the small server doesn't run out of memory:
```bash
sudo fallocate -l 2G /swapfile && sudo chmod 600 /swapfile
sudo mkswap /swapfile && sudo swapon /swapfile
echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
```

### 5. Created the Pipeline job
*New Item → Pipeline* named **Class-8-Create-Jenkins-Pipeline**, with:
- **Definition:** Pipeline script from SCM
- **SCM:** Git, Repository URL `https://github.com/ahdikureja/Class-8-Create-Jenkins-Pipeline.git`
- **Branch:** `*/main` (changed from the default `*/master`)
- **Script Path:** `Jenkinsfile`

**Build #1 result: `Finished: SUCCESS`**
```
test_app.py::test_home PASSED
test_app.py::test_health PASSED
============ 2 passed in 0.11s ============
Stage "Build Image" skipped due to when conditional
Stage "Push Image" skipped due to when conditional
[WS-CLEANUP] done
Build #1 succeeded
```

### 6. Automated builds with a GitHub webhook
- In Jenkins: enabled **GitHub hook trigger for GITScm polling**.
- In GitHub: *Settings → Webhooks → Add webhook*
  - Payload URL: `http://<EC2-PUBLIC-IP>:8080/github-webhook/`
  - Content type: `application/json`
  - Event: *Just the push event*
- The webhook showed a green ✓, and pushing a change now starts a new build automatically.

---

## Run it yourself

**Locally**
```bash
python3 -m venv venv && . venv/bin/activate
pip install -r requirements.txt
python -m pytest -v
python app.py            # open http://localhost:5000
```

**With Docker**
```bash
docker build -t class-8-create-jenkins-pipeline .
docker run -p 5000:5000 class-8-create-jenkins-pipeline
```

---

## Lessons learned

- **Use a virtual environment in `sh` steps.** Newer Ubuntu blocks a plain system-wide `pip install`
  with an *externally-managed-environment* error.
- **Each `sh` step is a new shell**, so the venv must be activated again in the Test stage.
- **Set the branch to `*/main`.** Jenkins defaults to `*/master`, and the build fails if the branch is wrong.
- **Tag before you push.** Pushing `:latest` only works if the image was actually tagged `latest`.
- **Keep secrets out of the Jenkinsfile.** Use Jenkins Credentials and single-quoted `sh` commands.
- **Small servers need care.** Disk/temp-space monitors can take the node offline, and swap helps with low memory.
- **The EC2 public IP changes** after a stop/start, so the webhook URL has to be updated.

---

## Acknowledgements

Thanks to **Plus W**, **Pak-Japan Centre** and my instructors for the Class 8 session.
The IT & Japanese language course is supported by **AOTS** and **OEC**.
