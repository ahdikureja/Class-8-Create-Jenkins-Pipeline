pipeline {
    agent any

    // Start a build automatically on every push (needs the GitHub plugin + webhook)
    triggers {
        githubPush()
    }

    // Docker stages are off by default so the first build works without Docker
    parameters {
        booleanParam(name: 'RUN_DOCKER', defaultValue: false,
                     description: 'Build the Docker image and push it to Docker Hub')
    }

    options {
        timeout(time: 30, unit: 'MINUTES')
        disableConcurrentBuilds()
        buildDiscarder(logRotator(numToKeepStr: '10'))
    }

    environment {
        APP_NAME = 'Class-8-Create-Jenkins-Pipeline'
        IMAGE    = 'your-dockerhub-username/class-8-create-jenkins-pipeline'   // <-- change this
        TAG      = "${BUILD_NUMBER}"
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        stage('Info') {
            steps {
                echo "App: ${APP_NAME} | Build: ${env.BUILD_NUMBER}"
                sh 'python3 --version'
            }
        }

        stage('Install') {
            steps {
                // A virtual environment avoids the "externally-managed-environment" pip error
                sh '''
                    python3 -m venv venv
                    . venv/bin/activate
                    pip install --upgrade pip
                    pip install -r requirements.txt
                '''
            }
        }

        stage('Test') {
            steps {
                // Each sh runs in a new shell, so activate the venv again
                sh '''
                    . venv/bin/activate
                    python -m pytest -v --junitxml=results.xml
                '''
            }
            post {
                always {
                    junit allowEmptyResults: true, testResults: 'results.xml'
                }
            }
        }

        stage('Build Image') {
            when { expression { params.RUN_DOCKER } }
            steps {
                sh "docker build -t ${IMAGE}:${TAG} -t ${IMAGE}:latest ."
            }
        }

        stage('Push Image') {
            when { expression { params.RUN_DOCKER } }
            steps {
                withCredentials([usernamePassword(
                    credentialsId: 'dockerhub-creds',
                    usernameVariable: 'DOCKER_USER',
                    passwordVariable: 'DOCKER_PASS')]) {
                    // Single quotes: the shell reads the secret, not Groovy
                    sh 'echo "$DOCKER_PASS" | docker login -u "$DOCKER_USER" --password-stdin'
                    sh "docker push ${IMAGE}:${TAG}"
                    sh "docker push ${IMAGE}:latest"
                }
            }
            post {
                always {
                    sh 'docker logout || true'
                }
            }
        }
    }

    post {
        success {
            echo "Build #${env.BUILD_NUMBER} succeeded"
        }
        failure {
            echo "Build #${env.BUILD_NUMBER} failed, check the Console Output"
        }
        always {
            cleanWs()
        }
    }
}
