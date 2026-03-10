# CLAUDE.md — IA CashFlow × SWARM-CORP

Fichier de contexte pour instances Claude Code
Dernière mise à jour : Mars 2026

---

## 1. QUI JE SUIS
Norman — Fondateur de IA CashFlow (iacashflow.pro)

- Entrepreneur individuel depuis sept. 2014 (11+ ans)
- SIREN : 807 606 504 | SIRET : 807 606 504 00023
- Contact : nks.avenir@gmail.com | +33 6 30 82 10 68
- Base : France — Full Remote / Digital Nomade (UTC-5 à UTC+8)
- Langues : Français (natif), Anglais (courant, assisté IA)

**Positionnement** : Sous-traitance digitale IA & IT tous domaines.
**Slogan** : "IA & IT — On prend tout, on livre vite, satisfait ou remboursé"
**TJM cible** : 350–600 €/jour | 45–80 €/heure

## 2. STACK TECHNIQUE
```
Mobile      : React Native, Expo
Backend/BDD : Supabase, PostgreSQL
IA          : Python, Claude API (Anthropic), LangChain, RAG, Fine-tuning
Prompting   : Prompt engineering avancé, orchestration multi-agents
DevOps      : Docker, CI/CD, GitHub Actions
Cloud       : AWS / GCP / Azure
Autres      : n8n, Zapier, Make, REST/GraphQL, Figma
```

## 3. SWARM-CORP — L'ARME SECRÈTE

### C'est quoi
Système propriétaire d'orchestration multi-agents Claude Code co-créé par Norman × Claude.
Plusieurs instances Claude Code tournent en parallèle sur un même projet, organisées en départements avec quality gates.

### Architecture actuelle (v3)
```
Opérateur Humain (Norman)
        │
    swarm.py (CLI Router)
        │
   ┌────┴────────────────────┐
   │                         │
TaskEngine              AgentManager
(engine.py)             (agents.py)
- DAG + topo sort       • Assignation smart
- SprintManager         • Prompts par rôle
- smart_assign()        • run_claude_command()
   │                         │
   └─────────┬───────────────┘
             │
        shared/ (filesystem IPC)
        ├── tasks/*.json
        ├── reviews/*.json
        ├── sprints/*.json
        └── results/merged/
             │
   ┌─────────┴──────────────┐
   │   N × Claude Code      │
   │                        │
   │ ENGINEERING (3)        │
   │  • eng-lead (Senior)   │
   │  • eng-backend (Mid)   │
   │  • eng-frontend (Mid)  │
   │                        │
   │ QA (2)                 │
   │  • qa-lead (Senior)    │
   │  • qa-auto (Mid)       │
   │                        │
   │ DEVOPS (1)             │
   │  • devops-eng          │
   │                        │
   │ SECURITY (1)           │
   │  • sec-auditor         │
   │                        │
   │ PRODUCT (1)            │
   │  • pm-lead             │
   └────────────────────────┘
             │
         GIT REPO
   (1 branche par agent)
```

### Commandes principales
```bash
python swarm.py decompose "Description du projet"   # Décompose en tâches
python swarm.py sprint plan --name "Sprint 1"       # Planifie sprint
python swarm.py sprint start                         # Lance sprint + assigne
python swarm.py dashboard                            # Monitoring live
python swarm.py review                               # Pipeline de review
python swarm.py evaluate                             # Score les soumissions
python swarm.py merge                                # Merge dans main
python swarm.py sprint close                         # Clôture + stats
python swarm.py hotfix "description"                 # Correctif urgent
```

### 3 modes d'exécution

| Mode | Usage | Avantage |
|------|-------|----------|
| parallel | Tâches indépendantes | Vitesse maximale |
| challenge | Même problème → plusieurs agents | Meilleure qualité |
| pipeline | Séquentiel avec dépendances | Cohérence garantie |

### Scaling

| Config | Agents actifs | Usage |
|--------|---------------|-------|
| STARTER | 3 (eng-lead, eng-backend, qa-lead) | Petits projets |
| STANDARD | 5 (+eng-frontend, sec-auditor) | Projets moyens |
| FULL | 8 (tous) | Grands projets |

### Claim client
> "Livraison x15-20 plus rapide qu'une équipe classique"

Ce chiffre provient de l'exécution parallèle des agents + automation des quality gates.
C'est notre différenciateur n°1 face aux concurrents.

---

## 4. GAPS CONNUS DANS SWARM-CORP v3
À corriger en priorité si tu travailles sur le code :

| # | Problème | Fichier | Sévérité |
|---|----------|---------|----------|
| ~~G1~~ | ~~quality_gate_score: 70 non enforced~~ **CORRIGÉ** | swarm.py:cmd_merge() | CRITIQUE |
| ~~G2~~ | ~~auto_approve_threshold / min_acceptable_score déclarés mais jamais lus~~ **CORRIGÉ** | swarm.py:cmd_merge() | MAJEUR |
| ~~G3~~ | ~~required_approvals: 2 non enforcé~~ **CORRIGÉ** | swarm.py:cmd_merge() | MAJEUR |
| ~~G4~~ | ~~Clés API en clair dans config.yaml~~ **CORRIGÉ** | config.yaml + .env.example + .gitignore | CRITIQUE (sécu) |
| ~~G5~~ | ~~Pas de retry/recovery si un agent crash~~ **CORRIGÉ** | agents.py:run_claude_command() + reassign_failed_task() | MAJEUR |
| ~~G6~~ | ~~_flatten_agents() dupliqué 3×~~ **CORRIGÉ** | utils.py:flatten_agents() (single source) | MOYEN |
| ~~G7~~ | ~~Scoring basé sur déclarations agent~~ **CORRIGÉ** | quality.py:score_submission() (tests/lint/diff/security réels) | MAJEUR |
| ~~G8~~ | ~~Pas de file locking~~ **CORRIGÉ** | utils.py:locked_file_read/write() + engine.py | MOYEN |

## 5. SERVICES COMMERCIAUX (pour les propositions clients)

| # | Service | Prix de base |
|---|---------|-------------|
| 1 | Dev site web sur mesure (React, Next.js) | 500 € |
| 2 | App mobile (React Native, Expo) | 1 000 € |
| 3 | Intégration IA/ML (LLM, NLP, CV) | 800 € |
| 4 | Agents IA & chatbots (RAG, Fine-tuning) | 600 € |
| 5 | Data Engineering & Pipelines | 700 € |
| 6 | Dashboard & Data Viz | 400 € |
| 7 | Cloud & DevOps setup | 500 € |
| 8 | Audit cybersécurité | 800 € |
| 9 | API & Intégrations | 300 € |
| 10 | Automatisation de processus | 250 € |
| 11 | Blockchain / Web3 | 1 000 € |
| 12 | UX/UI Design | 400 € |
| 13 | Maintenance & support | 200 €/mois |
| 14 | Migration legacy | 1 500 € |
| 15 | Gestion de projet / Scrum | 500 €/semaine |

## 6. PLATEFORMES ACTIVES (par priorité)

**Priorité 1** — En cours ou à activer immédiatement
- Upwork (profil Agency)
- Malt (marché FR)
- Fiverr (15 gigs IA/mobile)
- Toptal (screening en cours)
- Comet (missions FR grands comptes)

**Priorité 2** — Semaine 2
- Crème de la Crème, FreelanceRepublik, LeHibou (FR)
- Arc.dev, Turing, Lemon.io (EN remote)
- Pylote (synchro automatique 20+ plateformes FR)

**Canaux IA spécialisés**
- Outlier AI, Scale AI (revenus immédiats + crédibilité)
- PromptBase, FlowGPT (revenus passifs)
- Invisible AI (automation enterprise)

## 7. CONVENTIONS DE TRAVAIL

### Format de réponse attendu
- Code direct, pas d'introduction inutile
- Commentaires inline uniquement si la logique n'est pas évidente
- Si ambiguïté : poser 1 question précise avant de coder
- Toujours proposer la solution la plus simple qui fonctionne

### Livrables standards
- Apps mobiles : React Native + Expo + Supabase
- Systèmes IA : Python + Claude API + RAG si besoin
- Automatisation : n8n ou scripts Python selon la complexité
- Prompts : markdown structuré avec sections claires

### Garantie client
Tout livrable inclut la garantie "Satisfait ou Remboursé" — cela implique :
- Tests avant livraison systématiques
- Documentation minimale toujours fournie
- Délai de livraison respecté ou client prévenu 24h avant

## 8. CONTEXTE BUSINESS ACTUEL
- **Phase** : Lancement acquisition clients (plan 30 jours actif)
- **Objectif immédiat** : 3-5 contrats signés dans les 30 prochains jours
- **Pipeline actuel** : Construction des profils plateformes + cold outreach
- **Différenciateur principal** : SWARM-CORP (x15-20 vitesse) + garantie satisfait ou remboursé

**Ne jamais oublier dans les livrables** :
- Mentionner SWARM-CORP comme preuve de vitesse d'exécution
- La garantie satisfait ou remboursé réduit la friction client
- Positionnement "entreprise" (pas freelance solo) pour augmenter le ticket moyen
- Devis sous 24h, démarrage sous 48h = avantage compétitif fort

## 9. FICHIERS IMPORTANTS DU PROJET SWARM-CORP
```
swarm.py          ← CLI principal (point d'entrée opérateur)
engine.py         ← TaskEngine + SprintManager + DAG
agents.py         ← AgentManager + prompts + lancement
quality.py        ← QualityGate + scoring
dashboard.py      ← Monitoring live
config.yaml       ← Configuration complète (agents, qualité, sprints)
setup.sh          ← Installation initiale
prompts/          ← Templates de prompts par rôle
shared/           ← Bus de communication inter-agents (filesystem IPC)
agents/           ← Instructions courantes pour chaque agent
```

## 10. INSTRUCTIONS POUR CETTE INSTANCE CLAUDE CODE
Tu travailles sur le projet IA CashFlow / SWARM-CORP.

**Priorités dans cet ordre :**
1. ~~Corriger les gaps critiques (G1 enforcer quality gates)~~ **FAIT**
2. ~~Corriger G4 — sécuriser les clés API~~ **FAIT**
3. ~~Ajouter le mécanisme de recovery (G5 — agent timeout + réassignation)~~ **FAIT**
4. ~~Remplacer le scoring proxy par une vérification réelle (G7)~~ **FAIT**
5. ~~Dédupliquer _flatten_agents() (G6)~~ **FAIT**
6. ~~G2, G3 — Enforcer auto_approve, min_acceptable, required_approvals~~ **FAIT**
7. ~~G8 — File locking pour écriture parallèle~~ **FAIT**

**Règles absolues :**
- Ne jamais commiter de clé API dans le code
- Toujours tester le changement sur un sprint minimal avant de toucher le pipeline complet
- La compatibilité avec config.yaml existant doit être préservée (pas de breaking change)
- Chaque fix doit être dans sa propre branche (fix/G1-quality-gate, fix/G4-api-keys, etc.)

---
*IA CashFlow — iacashflow.pro — nks.avenir@gmail.com*
*SWARM-CORP v3 — Orchestration multi-agents Claude Code*
