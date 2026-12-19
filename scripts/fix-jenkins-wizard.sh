#!/bin/bash
set -e

sudo mkdir -p /etc/systemd/system/jenkins.service.d
sudo tee /etc/systemd/system/jenkins.service.d/override.conf > /dev/null << 'EOF'
[Service]
Environment="JAVA_OPTS=-Djava.awt.headless=true -Djenkins.install.runSetupWizard=false"
EOF

sudo tee /var/lib/jenkins/init.groovy.d/basic-setup.groovy > /dev/null << 'EOF'
import jenkins.model.*
import hudson.security.*
import jenkins.install.InstallState

def instance = Jenkins.get()
def realm = new HudsonPrivateSecurityRealm(false)
realm.createAccount("admin", "CampusMartLab2026")
instance.setSecurityRealm(realm)

def strategy = new FullControlOnceLoggedInAuthorizationStrategy()
strategy.setAllowAnonymousRead(false)
instance.setAuthorizationStrategy(strategy)

InstallState.INITIAL_SETUP_COMPLETED.initializeState()
instance.save()
EOF

sudo chown jenkins:jenkins /var/lib/jenkins/init.groovy.d/basic-setup.groovy
sudo systemctl daemon-reload
sudo systemctl restart jenkins
sleep 25
ps -ef | grep '[j]enkins.war'
curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8080/login
