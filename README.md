# Model deployment GCP commands

To support a YouTube [video](https://www.youtube.com/watch?v=IBXKbs-m3EE).

## Step 1. Build your model
Check the [model_development_example.py](src/model_development_example.py)

## Step 2. Create inference script
Check the [model_inference_example.py](src/model_inference_example.py)

## Step 3. Build inference service

## Files structure

check out the ml-service for [folder](src/ml-service/) structure and all the code that goes into the container.
- inference scripts
- api
- Dockerfile
- requirements


## Test locally

```bash
# from root of ml-service
pip install -r requirements.txt
uvicorn app.api:main --host 0.0.0.0 --port 8080 
```

You will see a message `Uvicorn running on http://0.0.0.0:8080`

Copy this link and paste in Google Chrome adding the docs endpoint: `http://0.0.0.0:8080/docs`

## Containerize the app

Download the docker engine from [here](https://docs.docker.com/engine/install/).
Run the Docker application, minimize it and go back to your terminal.

```bash
# from repo root
docker build -t app:local .
docker run -p 8080:8080 app:local
```

And now you can test it the same way, using the fastapi `/docs` endpoint.

## Deploy to GCP

### Enable billing
1. Log into your google account
2. Go to [console.cloud.google.com/billing](http://console.cloud.google.com/billing)
3. Add billing account
4. Add your address and payment details
5. Submit and enable billing

### Install & init gcloud CLI

Follow the [link](https://cloud.google.com/sdk/docs/install-sdk), choose your OS, and execute these steps to download, unzip and install Google Cloud CLI.

Then you need to restart terminal, alternatively you can run the `source ~/.zshrc` command to read in the added gcloud path from your startup script.

### Create a new project

Go to [https://console.cloud.google.com/](https://console.cloud.google.com/)

- In the top bar, click the **Project dropdown** → **"New Project"**.
- Enter:
    - **Project name:** something like `ml-deployment-demo`
    - **Organization:** choose your organization or "No organization"
    - **Location:** leave as default
- Click **Create**
    
    Wait a few seconds — you’ll see a confirmation toast.
    
- In the same dropdown, **switch to the new project** (click it to make it active).
- Copy the **Project ID** — it looks like:
    
    ```
    gcp-deploy-demo-xxxxx
    ```
    
Save this project id somewhere handy, because we’re going to use this a few times as we go.

### Select this project in your CLI

In terminal run these two commands:

`gcloud config set project <PROJECT_ID>`
`gcloud config set run/region us-central1`

So every later CLI command uses the right project & region.

### Enable required APIs

```bash
gcloud services enable run.googleapis.com artifactregistry.googleapis.com cloudbuild.googleapis.com iam.googleapis.com```
```

This turns on Cloud Run, Artifact Registry (image store), Cloud Build (build service), IAM (permissions).

### Create Artifact Registry repository

```bash
gcloud artifacts repositories create ml-repo --repository-format=docker --location=us-central1
```

Running this we are creating a named (ml-repo) place to store your container images

## Push container to Google Cloud

We’ve tested our container locally, everything works, now let’s push it to Google Cloud so Cloud Run can use it.

```bash
# from project root (Dockerfile level)
gcloud builds submit --tag us-central1-docker.pkg.dev/<PROJECT_ID>/ml-repo/ml-service
```

- This command **builds the Docker image in Cloud Build**,
- pushes it to your **Artifact Registry** (`ml-repo`),
- and tags it `ml-service`.

This might take a few minutes the first time because it uploads dependencies.

### What you should now see in Console

| Console Section | What You’ll Find | URL |
| --- | --- | --- |
| **Cloud Build → Build history** | Build logs, status, build time | console.cloud.google.com/cloud-build/builds |
| **Artifact Registry → ml-repo** | Your pushed image (`ml-service:latest`) | console.cloud.google.com/artifacts |
| **IAM → Service accounts** | New Cloud Build SA added | console.cloud.google.com/iam-admin/serviceaccounts |
|  |  |  |

### **See Cloud Build & Artifact Registry in Billing usage**

These appear once you’ve done at least one build or pushed one image.

**How to view it:**

1. Go to 👉 https://console.cloud.google.com/billing
2. Select your **active billing account** (the one linked to your project).
3. In the left menu, click **“Reports”** or **“Cost breakdown.”**
4. Choose the **Project** (e.g., `ml-deployment-demo-xxxxxx`) from the dropdown at the top.
5. Scroll down to the **“Service”** column — you should see:
    - `Cloud Build`
    - `Artifact Registry`
    - (Later, `Cloud Run` after you deploy)

This confirms Google has recorded those services under your billing.

Usage and costs for services like **Cloud Build**, **Artifact Registry**, and **Cloud Run** are processed asynchronously.

- It can take **3–24 hours** (sometimes up to **48 hours**) after your first successful build or deployment before they appear in **Billing → Reports**.

### **When they’ll show up in Reports**

You’ll typically start seeing lines like:

```sql
Service            Usage cost
Cloud Build        $0.00
Artifact Registry  $0.00
Cloud Run          $0.00
```

within **the next 12–24 hours**


## Deploy ml-service

Once you confirm that the image is there (Artifact Registry), you’re ready to run:

```bash
gcloud run deploy ml-service \
  --image us-central1-docker.pkg.dev/<PROJECT_ID>/ml-repo/ml-service \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated
```

### What happens:

- Cloud Run creates a **serverless container** from your image.
- It automatically allocates an HTTPS endpoint.

And you’ll see your deployed service in **Cloud Run → Services** in the console.

If you check terminal again:

```bash
Service [ml-service] revision [ml-service-00001-xfc] has been deployed and is serving 100 percent of traffic.
Service URL: https://ml-service-xxxxxxx.us-central1.run.app
```

**That URL is your live inference API endpoint.**

Let’s test it.

## Inference

Grab that url, add a predict endpoint at the end, and pass in your features

### Curl example
```bash
curl -X POST https://ml-service-xxxxxxx.us-central1.run.app/predict \
  -H "Content-Type: application/json" \
  -d '{
    "features": {
        "featuere_1": 41,
        "feature_2": "Some category",
        "feature_3": ...,
    }
}'
```

### Python example
```python
import requests

# === CONFIGURATION ===
# Replace this with your Cloud Run service URL !! DON'T FORGET THE /predict endpoint!!
SERVICE_URL = "https://ml-service-xxxxx.us-central1.run.app/predict"

payload = {
    "features": {
        "featuere_1": 41,
        "feature_2": "Some category",
        "feature_3": ...,
    }
}


def get_prediction():
    print("Sending request to public Cloud Run endpoint...")
    response = requests.post(SERVICE_URL, json=payload)
    print("Status code:", response.status_code)
    print("Response:", response.text)

get_prediction()
```

## Authentication

We’ve deployed our model with `--allow-unauthenticated` flag. That makes it publicly callable — anyone with the URL can hit your `/predict` endpoint. 

Let’s now make it accessible for authorized users only.

### Terminate current deploy

```bash
gcloud run services delete ml-service \
  --region us-central1 \
  --platform managed
```

*This doesn’t delete your container image from Artifact Registry — it just removes the running service.*

Redeploy with authentication. 

```bash
gcloud run deploy ml-service \
  --image us-central1-docker.pkg.dev/<PROJECT_ID>/ml-repo/ml-service \
  --platform managed \
  --region us-central1
```

This really is the same command, only without the `--allow-unauthenticated`

### Add allowed users

#### Give yourself (or other users) access using a gmail account name

```bash
gcloud run services add-iam-policy-binding ml-service \
  --member="user:<username>@gmail.com" \
  --role="roles/run.invoker" \
  --region us-central1 \
  --platform managed

```

So when an authorized user wants to query the model, they first need to login to google from their command line, there are two steps:

1. Install the Google Cloud CLI (if not installed).
2. Log into google account (for which authentication was given)
3. Authenticate:
    
    ```bash
    gcloud auth login
    
    ```   

This opens a browser window asking them to sign in with their Google account.

4. Query model

```bash
curl -X POST https://ml-service-xxxxx.us-central1.run.app/predict \
  -H "Authorization: Bearer $(gcloud auth print-identity-token)" \
  -H "Content-Type: application/json" \
  -d '{
    "features": {
        "featuere_1": 41,
        "feature_2": "Some category",
        "feature_3": ...,
    }
}'
```

*If you want to get your identity token, you can run:*
`gcloud auth print-identity-token`

### Provide access through Service Account

#### Create the service account (if missing)

Create it with:

```bash
gcloud iam service-accounts create ml-invoker \
  --display-name="ML-SERVICE INVOKER" \
  --project ml-deployment-demo-xxxxx

```

*Verify that it exists*
```bash
gcloud iam service-accounts list --project ml-deployment-demo-476110
```

#### Grant access to your deployment to this service account 
Or give `ml-invoker@<PROJECT_ID>.iam.gserviceaccount.com` permission to call your private Cloud Run endpoint.

```bash
gcloud run services add-iam-policy-binding ml-service \
  --member="serviceAccount:ml-invoker@ml-deployment-demo-xxxxx.iam.gserviceaccount.com" \
  --role="roles/run.invoker" \
  --region us-central1 \
  --platform managed
```

Now *anyone who can authenticate as that service account* can call your endpoint.

In order to give them the possibility to authenticate as this service account, you need to generate a key.

#### Generate access key

This is the most common method for developers or other systems (like CI pipelines or backend servers).

You create a JSON key file once:

```bash
gcloud iam service-accounts keys create ml-invoker-key.json \
  --iam-account=ml-invoker@ml-deployment-demo-xxxxx.iam.gserviceaccount.com
```

Then you **securely share** that file (never by email — use Secret Manager or similar).

---

#### Other users can authenticate with this key as follows

When they want to query your model, they run:

```bash
gcloud auth activate-service-account \
  --key-file=ml-invoker-key.json
```
Make sure to provide the correct path to ml-envoker-key.json.

That makes their `gcloud` session impersonate the service account.


#### They get a token and call the API

```bash
TOKEN=$(gcloud auth print-identity-token)

curl -X POST https://ml-service-xxxxx.us-central1.run.app/predict \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "features": {
        "featuere_1": 41,
        "feature_2": "Some category",
        "feature_3": ...,
    }
}'

```

That works because:

- The token is now issued *for the service account*.
- That service account has `roles/run.invoker`.
- Cloud Run sees the token’s identity → allows the request.
- 

## Cleaning up your GCP environment prevents surprise charges and keeps your account tidy.

### Overview

You deployed (and maybe tested) these components:

1. **Cloud Run service** (your live model)
2. **Artifact Registry repository** (stores your container image)
3. **Cloud Build** (used for building images)
4. **Service account(s)** (like `ml-invoker`)
5. **Project** (contains everything)
6. **Billing account** (pays for project resources)

You can delete **just the resources** or the **entire project**.

If your project exists only for this model, deleting the *whole project* is the simplest and safest cleanup.

### Delete the entire project (recommended)

This automatically deletes:

- Cloud Run, Artifact Registry, Cloud Build history
- IAM bindings, logs, and API configs
- Any other GCP resources inside that project

Run this command:
    
```bash
gcloud projects delete <PROJECT_ID>

```

Example:

```bash
gcloud projects delete ml-deployment-demo-xxxxx

```

You’ll see a confirmation like:

```
Project [ml-deployment-demo-xxxxx] marked for deletion.
It will be deleted after 30 days.

```

Done — this schedules the project for deletion (you can still restore it within 30 days if needed).

You can check this in the UI by going into google cloud main page and trying to select a project. [https://console.cloud.google.com/welcome/new](https://console.cloud.google.com/welcome/new)

Or you can use the cli to check that this project is deleted: `gcloud projects list`
    
## Delete or close your **billing account**
    
⚠️ Only do this if you have no other active projects tied to it.

### From the Google Cloud Console

1. Go to [**Billing Accounts** page**](https://console.cloud.google.com/billing)
2. Click your billing account name.
3. At the top, click **“Account management”** tab.
4. Click **“Close billing account”**.
 - You might need to remove all associated projects first.
 - It will say *“This billing account is closed and cannot be used to pay for any resources.”*


### Verify cleanup

To confirm nothing is left:

```bash
gcloud services list --enabled
```

Everything should now show **empty** or “API not enabled.”
