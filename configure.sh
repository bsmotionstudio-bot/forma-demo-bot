#!/usr/bin/env bash
set -euo pipefail
p=forma-sport-analytics
n=307262849448
sa=forma-publisher@$p.iam.gserviceaccount.com
repo=bsmotionstudio-bot/forma-demo-bot
[[ $(gcloud projects describe "$p" --format='value(projectNumber)') == "$n" ]] || { echo "Sprawdz konto Google."; exit 1; }
g(){ gcloud "$@" --project="$p" --quiet; }
g services enable iam.googleapis.com iamcredentials.googleapis.com sts.googleapis.com firebasehosting.googleapis.com
if ! g iam service-accounts describe "$sa" >/dev/null 2>&1; then
 g iam service-accounts create forma-publisher --display-name='FORMA Firebase Hosting'
 sleep 12
fi
for role in firebasehosting.admin serviceusage.apiKeysViewer; do
 g projects add-iam-policy-binding "$p" --member="serviceAccount:$sa" --role="roles/$role" --condition=None >/dev/null
done
pool(){ g iam workload-identity-pools "$@" --location=global; }
if ! pool describe forma-ci >/dev/null 2>&1; then
 pool create forma-ci --display-name='FORMA GitHub'
fi
condition="assertion.repository_id=='1502508007' && assertion.repository_owner_id=='370862723' && assertion.repository=='$repo' && assertion.ref=='refs/heads/main' && assertion.workflow_ref=='$repo/.github/workflows/publish.yml@refs/heads/main' && (assertion.event_name=='push' || assertion.event_name=='workflow_dispatch')"
if pool providers describe github --workload-identity-pool=forma-ci >/dev/null 2>&1; then
 op=update-oidc
else
 op=create-oidc
fi
pool providers "$op" github --workload-identity-pool=forma-ci --issuer-uri=https://token.actions.githubusercontent.com --attribute-mapping='google.subject=assertion.sub,attribute.repository_id=assertion.repository_id' --attribute-condition="$condition"
g iam service-accounts add-iam-policy-binding "$sa" --role=roles/iam.workloadIdentityUser --member="principal://iam.googleapis.com/projects/$n/locations/global/workloadIdentityPools/forma-ci/subject/repo:bsmotionstudio-bot@370862723/forma-demo-bot@1502508007:ref:refs/heads/main" >/dev/null
echo 'FORMA OK. Uprawnienia moga aktywowac sie przez kilka minut. Wroc do czatu.'
