#!/bin/bash
set -e

sudo sed -i 's|^JAVA_ARGS=.*|JAVA_ARGS="-Djava.awt.headless=true -Djenkins.install.runSetupWizard=false"|' /etc/default/jenkins

sudo mkdir -p /var/lib/jenkins/init.groovy.d
sudo tee /var/lib/jenkins/init.groovy.d/basic-setup.groovy > /dev/null << 'EOF'
import jenkins.model.*
import hudson.security.*
import jenkins.install.InstallState

def instance = Jenkins.get()
def hudsonRealm = new HudsonPrivateSecurityRealm(false)
if (instance.getSecurityRealm() instanceof HudsonPrivateSecurityRealm) {
  hudsonRealm = instance.getSecurityRealm()
} else {
  instance.setSecurityRealm(hudsonRealm)
}
if (hudsonRealm.getUser("admin") == null) {
  hudsonRealm.createAccount("admin", "CampusMartLab2026")
}
def strategy = new FullControlOnceLoggedInAuthorizationStrategy()
strategy.setAllowAnonymousRead(false)
instance.setAuthorizationStrategy(strategy)
instance.setInstallState(InstallState.INITIAL_SETUP_COMPLETED)
instance.save()
EOF

sudo chown -R jenkins:jenkins /var/lib/jenkins/init.groovy.d
sudo usermod -aG docker jenkins
sudo systemctl restart jenkins
sleep 25
sudo systemctl is-active jenkins
curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8080/login
