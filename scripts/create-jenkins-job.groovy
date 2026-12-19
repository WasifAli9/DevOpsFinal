import jenkins.model.*
import hudson.model.*
import hudson.plugins.git.*
import org.jenkinsci.plugins.workflow.job.WorkflowJob
import org.jenkinsci.plugins.workflow.cps.CpsScmFlowDefinition
import com.cloudbees.plugins.credentials.*
import com.cloudbees.plugins.credentials.domains.*
import com.cloudbees.plugins.credentials.impl.*
import hudson.util.Secret

def jenkins = Jenkins.get()

def tokenFile = new File("/tmp/dockerhub.token")
if (!tokenFile.exists()) {
  throw new RuntimeException("Docker Hub token file is missing")
}
def dockerToken = tokenFile.text.trim()

def store = jenkins.getExtensionList("com.cloudbees.plugins.credentials.SystemCredentialsProvider")[0].getStore()
def domain = Domain.global()

def existing = CredentialsProvider.lookupCredentials(StandardUsernamePasswordCredentials.class, jenkins, null, null)
existing.findAll { it.id == "dockerhub-creds" }.each { store.removeCredentials(domain, it) }

def creds = new UsernamePasswordCredentialsImpl(
  CredentialsScope.GLOBAL,
  "dockerhub-creds",
  "Docker Hub login",
  "wasifali9",
  dockerToken
)
store.addCredentials(domain, creds)

if (jenkins.getItem("CampusMart-Pipeline") != null) {
  jenkins.getItem("CampusMart-Pipeline").delete()
}

def job = jenkins.createProject(WorkflowJob.class, "CampusMart-Pipeline")
def scm = new GitSCM("https://github.com/WasifAli9/DevOpsFinal.git")
scm.branches = [new BranchSpec("*/main")]
def definition = new CpsScmFlowDefinition(scm, "Jenkinsfile")
definition.setLightweight(true)
job.setDefinition(definition)
job.addTrigger(new com.cloudbees.jenkins.GitHubPushTrigger())
job.save()

println("Jenkins job created")
