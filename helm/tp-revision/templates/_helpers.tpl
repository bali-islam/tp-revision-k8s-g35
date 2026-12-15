{{/* Nom du chart */}}
{{- define "tp-revision.name" -}}
{{- .Chart.Name | trunc 63 | trimSuffix "-" -}}
{{- end -}}
{{/* Nom complet préfixé par la release : évite les collisions entre installations */}}
{{- define "tp-revision.fullname" -}}
{{- if contains .Release.Name (include "tp-revision.name" .) -}}
{{- .Release.Name | trunc 63 | trimSuffix "-" -}}
{{- else -}}
{{- printf "%s-%s" .Release.Name (include "tp-revision.name" .) | trunc 63 | trimSuffix "-" -}}
{{- end -}}
{{- end -}}

{{/* Labels communs, standards Kubernetes */}}
{{- define "tp-revision.labels" -}}
app.kubernetes.io/name: {{ include "tp-revision.name" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
app.kubernetes.io/version: {{ .Chart.AppVersion | quote }}
app.kubernetes.io/managed-by: {{ .Release.Service }}
helm.sh/chart: {{ printf "%s-%s" .Chart.Name .Chart.Version }}
{{- end -}}

{{/* Référence d'image : registry/composant:tag */}}
{{- define "tp-revision.image" -}}
{{- printf "%s/%s:%s" .root.Values.image.registry .component
      (default .root.Chart.AppVersion .root.Values.image.tag) -}}
{{- end -}}

{{/* Nom du Secret : celui fourni, sinon celui du chart */}}
{{- define "tp-revision.postgresSecret" -}}
{{- if .Values.postgres.existingSecret -}}
{{- .Values.postgres.existingSecret -}}
{{- else -}}
{{- printf "%s-postgres" (include "tp-revision.fullname" .) -}}
{{- end -}}
{{- end -}}

{{/* Labels de sélection des Pods */}}
{{- define "tp-revision.selectorLabels" -}}
app.kubernetes.io/name: {{ include "tp-revision.name" .root }}
app.kubernetes.io/instance: {{ .root.Release.Name }}
app.kubernetes.io/component: {{ .component }}
{{- end -}}
{{/* Variables d'environnement des backends */}}
{{- define "tp-revision.backendEnv" -}}
envFrom:
  - configMapRef:
      name: {{ include "tp-revision.fullname" .root }}-config
env:
  - name: DB_USER
    valueFrom:
      secretKeyRef:
        name: {{ include "tp-revision.postgresSecret" .root }}
        key: POSTGRES_USER
  - name: DB_PASSWORD
    valueFrom:
      secretKeyRef:
        name: {{ include "tp-revision.postgresSecret" .root }}
        key: POSTGRES_PASSWORD
{{- end -}}
