# TP de révision Kubernetes — ArtiK8s

Application support du tutoriel EFIlearn **« Réviser Kubernetes à travers les objets de base et
trois méthodes de déploiement »**. La même application est déployée de trois façons :
manifests YAML, chart Helm, puis ArgoCD en GitOps.

## L'application

Un mini-gestionnaire d'articles, volontairement simple, mais assez réaliste pour mobiliser
tous les objets Kubernetes de base.

| Composant | Rôle | Techno | Port |
|---|---|---|---|
| `frontend` | Page web unique : formulaire de publication + liste des articles | nginx + HTML/JS | 8080 |
| `backend-write` | API d'écriture : `POST /api/write/articles` | FastAPI (Python) | 8000 |
| `backend-read` | API de lecture : `GET /api/read/articles` + `/api/read/load` pour le HPA | FastAPI (Python) | 8000 |
| `postgres` | Base de données | postgres:16-alpine | 5432 |

Les deux backends sont joints depuis le navigateur par des chemins de même origine
(`/api/write`, `/api/read`) : c'est l'**Ingress** qui route vers le bon Service.

```
navigateur ──▶ Ingress artik8s.efi.local
                 ├── /            ──▶ svc/frontend      ──▶ pods frontend
                 ├── /api/write   ──▶ svc/backend-write ──▶ pods backend-write ──┐
                 └── /api/read    ──▶ svc/backend-read  ──▶ pods backend-read  ──┤
                                                                                 ▼
                                                              svc/postgres ──▶ pod postgres ──▶ PVC ──▶ PV
```

## Arborescence

```
tp-revision-k8s/
├── apps/                        Code source et Dockerfiles
│   ├── frontend/                nginx + index.html (fetch vers /api/*)
│   ├── backend-write/           FastAPI — insertion d'articles
│   └── backend-read/            FastAPI — lecture + endpoint de charge CPU
├── k8s/                         Méthode 1 — 15 manifests numérotés dans l'ordre d'application
├── helm/tp-revision/            Méthode 2 — chart complet (values.yaml + values-prod.yaml)
├── argocd/                      Méthode 3 — AppProject + 2 Applications (YAML et Helm)
└── scripts/build-and-push.sh    Construction et publication des trois images
```

## Prérequis

- Cluster Kubernetes v1.27+ avec `kubectl` configuré en admin
- Un **Ingress Controller** (ingress-nginx) — sinon l'Ingress ne route rien
- **Metrics Server** — sinon le HPA reste en `<unknown>`
- Helm v3 pour la méthode 2, ArgoCD pour la méthode 3
- Un registre d'images accessible depuis le cluster

## Démarrage rapide

### 0. Construire les images

```bash
REGISTRY=registry.efi-academy.com/tp-revision TAG=1.0.0 ./scripts/build-and-push.sh
```

Adaptez ensuite le champ `image:` des Deployments (`k8s/`) ou `image.registry` (`helm/values.yaml`).

### Méthode 1 — Manifests YAML

```bash
kubectl apply -f k8s/                       # l'ordre des noms de fichiers suffit
kubectl get all,pvc,ingress,hpa -n tp-revision
```

### Méthode 2 — Helm

```bash
helm lint helm/tp-revision
helm template artik8s helm/tp-revision | less        # inspecter avant d'appliquer
helm upgrade --install artik8s helm/tp-revision \
  --namespace tp-revision-helm --create-namespace --wait
helm status artik8s -n tp-revision-helm
```

Production : `-f helm/tp-revision/values.yaml -f helm/tp-revision/values-prod.yaml`

### Méthode 3 — ArgoCD

```bash
kubectl apply -f argocd/00-project.yaml
kubectl apply -f argocd/01-application-yaml.yaml     # déploie k8s/
kubectl apply -f argocd/02-application-helm.yaml     # déploie helm/tp-revision/
argocd app get artik8s-yaml
argocd app sync artik8s-yaml
```

⚠️ Remplacez `repoURL` par l'URL de **votre** dépôt Git : en GitOps, c'est Git qui est la
source de vérité, pas votre poste.

### Accès à l'application

```bash
# Récupérer l'IP du contrôleur Ingress
kubectl get svc -n ingress-nginx ingress-nginx-controller

# Résolution locale
echo "<IP_INGRESS>  artik8s.efi.local" | sudo tee -a /etc/hosts

# Ou sans Ingress :
kubectl port-forward -n tp-revision svc/frontend 8080:80
```

## Nettoyage

```bash
kubectl delete -f k8s/ ; kubectl delete pv postgres-pv
helm uninstall artik8s -n tp-revision-helm
kubectl delete -f argocd/
```

Le PV est en `Retain` : le répertoire `/mnt/data/postgres-tp` du nœud doit être supprimé à la main.
