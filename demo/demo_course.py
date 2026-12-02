"""Projet de démonstration complet.

Le contenu ci-dessous a été rédigé à l'avance. Il est injecté par un fournisseur
d'IA simulé (DemoProvider) qui répond aux vrais prompts du studio : la
démonstration emprunte donc exactement le même circuit que la génération par IA
(prompts, validation JSON, fusion, contrôle qualité, export), sans clé API.

Entreprises et personnages : tous fictifs.
"""
from __future__ import annotations

import json
import re

from studio.ai.base import GenerationParams, LLMResponse, UsageTracker
from studio.content.llm import LLMGenerator
from studio.models import TrainingInput
from studio.pipeline import Pipeline, new_project_from_inputs
from studio.projects import store
from studio.render.template import load_template

DEMO_INPUTS = TrainingInput(
    title="Gagner du temps avec l'IA générative : des prompts fiables pour managers",
    objectives=[
        "Rédiger un prompt structuré qui produit un livrable exploitable du premier coup",
        "Vérifier la fiabilité d'une réponse générée avant de l'utiliser",
        "Intégrer l'IA dans une tâche récurrente de son poste",
    ],
    audience="managers et assistants de direction de PME",
    level="débutant", participants=8, duration_hours=3.5, days=0.5, slides_target=20,
    sector="PME multisecteurs",
    context=("Les équipes utilisent déjà des assistants d'IA, chacun à sa manière et sans règle commune. "
             "La direction veut des usages qui fassent gagner du temps, sans erreur diffusée ni donnée sensible exposée."),
    tone="professionnel, concret et rassurant", visual_style="sobre et structuré",
    tools_concepts=["prompt", "hallucination", "données personnelles"],
    cases_target=10, qcm_target=30,
    price="Intra-entreprise : sur devis (exemple fictif)", access_delay="2 à 4 semaines après validation du devis",
    contact="contact@exemple.fr (fictif)", handicap_referent="Référent handicap : à désigner (exemple fictif)",
    location="Dans les locaux du client, salle équipée d'un vidéoprojecteur",
)

PLAN = {
    "analysis": {
        "summary": ("Des managers et assistants de PME utilisent l'IA générative de façon intuitive. La formation "
                    "installe une méthode commune pour obtenir des livrables utilisables, les vérifier et les intégrer au quotidien."),
        "stakes": ["Réduire le temps passé à reformuler des demandes à l'IA et à corriger ses réponses.",
                   "Éviter la diffusion d'informations erronées produites par l'IA.",
                   "Protéger les données personnelles des clients et des salariés.",
                   "Ancrer au moins un usage utile et durable par participant."],
        "audience_profile": "Managers de proximité et assistants de direction, utilisateurs occasionnels d'un assistant d'IA, sans formation préalable.",
        "prerequisites": ["Savoir utiliser un navigateur web et une messagerie.", "Avoir accès à un assistant d'IA autorisé par l'entreprise."],
        "vigilance": ["Hétérogénéité probable : certains utilisent l'IA chaque jour, d'autres jamais. Constituer des binômes mixtes.",
                      "Rappeler dès l'ouverture la règle : aucune donnée personnelle réelle dans les exercices."],
    },
    "objectives": [
        {"id": "O1", "text": "Rédiger un prompt structuré qui produit un livrable exploitable du premier coup",
         "operational": ["Formuler les cinq éléments d'un prompt : rôle, contexte, tâche, format, critères de qualité.",
                         "Améliorer un prompt en une itération à partir d'une réponse insatisfaisante."],
         "criterion": "Le prompt rédigé contient les cinq éléments et produit un livrable utilisable sans réécriture majeure.",
         "competency": "Piloter un assistant d'IA par des consignes précises"},
        {"id": "O2", "text": "Vérifier la fiabilité d'une réponse générée avant de l'utiliser",
         "operational": ["Repérer les signaux d'une hallucination : chiffres sans source, références invérifiables, assurance excessive.",
                         "Appliquer une grille de vérification en quatre points avant toute diffusion.",
                         "Décider d'utiliser, corriger ou écarter une réponse selon son niveau de risque."],
         "criterion": "Sur un texte fourni, la personne identifie les affirmations à vérifier et justifie sa décision avec la grille.",
         "competency": "Exercer un esprit critique sur les productions de l'IA"},
        {"id": "O3", "text": "Intégrer l'IA dans une tâche récurrente de son poste",
         "operational": ["Choisir une tâche récurrente à fort gain de temps et à faible risque.",
                         "Rédiger le prompt réutilisable et la règle de vérification associés à cette tâche."],
         "criterion": "La personne repart avec une fiche d'usage testée : tâche, prompt modèle, contrôle, gain attendu.",
         "competency": "Transformer une pratique de travail avec l'IA"},
    ],
    "program": {
        "context": ("Dans de nombreuses PME, l'IA générative est entrée dans les bureaux par les usages individuels. "
                    "Faute de méthode, les résultats sont inégaux : réponses vagues, temps perdu à reformuler, informations "
                    "inexactes reprises telles quelles. Cette demi-journée donne aux managers et assistants une méthode simple, "
                    "un réflexe de vérification et un premier usage concret à déployer dès le lendemain."),
        "general_objectives": ["Utiliser l'IA générative de manière efficace, vérifiée et responsable dans son travail quotidien."],
        "competencies": ["Piloter un assistant d'IA par des consignes précises", "Exercer un esprit critique sur les productions de l'IA",
                         "Transformer une pratique de travail avec l'IA"],
        "expected_results": ["Des comptes rendus, courriels et synthèses obtenus en une ou deux itérations au lieu de cinq ou six.",
                             "Aucune réponse de l'IA diffusée sans vérification des faits sensibles.",
                             "Un usage récurrent formalisé par participant, partageable avec l'équipe."],
        "resources": ["Accès à un assistant d'IA validé par l'entreprise (un poste pour deux participants minimum)",
                      "Jeu de documents fictifs fourni par le formateur"],
    },
    "sequences": [
        {"id": "S1", "title": "Ouverture : vos usages et vos attentes",
         "key_messages": ["Partir des usages réels du groupe", "Fixer la règle : aucune donnée personnelle réelle"]},
        {"id": "S2", "title": "Le prompt en cinq éléments",
         "key_messages": ["Un prompt efficace précise rôle, contexte, tâche, format et critères de qualité",
                          "Le contexte fourni compte plus que la formulation",
                          "Itérer : corriger la consigne plutôt que la réponse"]},
        {"id": "S3", "title": "Vérifier avant de diffuser",
         "key_messages": ["L'IA produit du plausible, pas du vrai : une hallucination a l'air convaincante",
                          "Vérifier en priorité les chiffres, noms, dates, références et citations",
                          "Le niveau de vérification dépend du risque de l'usage",
                          "Jamais de données personnelles dans un outil non validé"]},
        {"id": "S4", "title": "Mon premier usage récurrent",
         "key_messages": ["Choisir une tâche fréquente, chronophage et à faible risque",
                          "Un prompt modèle réutilisable vaut mieux que dix prompts improvisés",
                          "Associer chaque usage à une règle de vérification"]},
        {"id": "S5", "title": "Clôture : évaluation et plan d'action",
         "key_messages": ["Vérifier l'atteinte des objectifs", "S'engager sur une première action datée"]},
    ],
}

ACTIVITIES = {
    "S2": {"activities": [{
        "id": "A1", "title": "Atelier : du prompt vague au prompt structuré",
        "goal": "Rédiger un prompt en cinq éléments qui produit un compte rendu de réunion exploitable.",
        "organisation": "Binômes devant un poste, puis mise en commun.",
        "instruction": ("Vous disposez des notes brutes d'une réunion d'équipe fictive (fiche A1). Étape 1 : demandez à l'IA "
                        "« Fais un compte rendu de ces notes » et conservez la réponse. Étape 2 : rédigez un prompt complet "
                        "avec rôle, contexte, tâche, format et critères de qualité. Comparez les deux réponses. Durée : 30 minutes. "
                        "Livrable : votre prompt final et une phrase expliquant ce qui a le plus amélioré la réponse."),
        "materials": ["Fiche A1 : notes brutes de réunion (fictives)", "Carte mémo des cinq éléments", "Un poste avec l'assistant d'IA pour deux"],
        "steps": ["3 min : démonstration du formateur sur un autre exemple", "5 min : premier essai avec le prompt vague",
                  "12 min : rédaction du prompt en cinq éléments et nouvel essai", "5 min : une itération d'amélioration",
                  "5 min : mise en commun de trois binômes"],
        "expected_output": "Un prompt en cinq éléments et un compte rendu structuré (décisions, actions, responsables, échéances) utilisable tel quel.",
        "restitution": "Trois binômes projettent leurs deux réponses côte à côte ; le groupe identifie l'élément du prompt qui a fait la différence.",
        "debrief": ("Quel élément a le plus changé la réponse ? Pourquoi le format demandé facilite-t-il la relecture ? "
                    "Qu'auriez-vous dû préciser dès le départ ? Faire constater que le contexte et le format comptent davantage que la tournure."),
        "key_takeaways": ["Le contexte et le format font la qualité de la réponse.", "On corrige la consigne, pas la réponse."],
        "success_criteria": ["Les cinq éléments sont présents dans le prompt.", "Le compte rendu obtenu liste décisions, actions, responsables et échéances.",
                             "Une seule itération suffit pour obtenir un résultat exploitable."]}], "cases": []},
    "S3": {"activities": [
        {"id": "A2", "title": "Mise en situation : défendre une vérification",
         "goal": "Justifier auprès d'un interlocuteur pressé la nécessité de vérifier une réponse de l'IA.",
         "organisation": "Trinômes : collaborateur, manager pressé, observateur. Deux rotations.",
         "instruction": ("Lisez la fiche C1. Le collaborateur doit convaincre son manager de ne pas envoyer tel quel un courriel "
                         "rédigé par l'IA, en citant les éléments à vérifier et le temps nécessaire. Le manager joue l'objection « on n'a pas le temps ». "
                         "L'observateur note les arguments utilisés. 5 minutes par jeu, deux rotations, puis débrief."),
         "materials": ["Fiche de situation C1", "Grille d'observation", "Chronomètre"],
         "steps": ["3 min : lecture de la fiche et répartition des rôles", "5 min : premier jeu", "3 min : retour de l'observateur",
                   "5 min : second jeu avec rotation", "4 min : débrief collectif"],
         "expected_output": "Une argumentation courte : ce qui doit être vérifié, pourquoi, en combien de temps.",
         "restitution": "Chaque observateur partage l'argument le plus convaincant entendu.",
         "debrief": "Quel argument a fait céder le manager ? Comment présenter la vérification comme un gain plutôt qu'une perte de temps ?",
         "key_takeaways": ["Un argument concret (une erreur précise repérée) convainc mieux qu'un principe général."],
         "success_criteria": ["Au moins deux éléments précis à vérifier sont cités.", "Le temps de vérification est estimé.",
                              "Le ton reste factuel face à l'objection."]},
        {"id": "A3", "title": "Étude de cas : la note de synthèse trop belle pour être vraie",
         "goal": "Appliquer la grille de vérification à un document produit par l'IA et décider de son utilisation.",
         "organisation": "Sous-groupes de 3 ou 4.",
         "instruction": ("Lisez la note de synthèse du cas C2, générée par l'IA. Repérez toutes les affirmations à vérifier, "
                         "classez-les avec la grille en quatre points, puis décidez : utiliser, corriger ou écarter. "
                         "Durée : 25 minutes. Livrable : le tableau des affirmations et votre décision argumentée."),
         "materials": ["Fiche cas C2 et note de synthèse fictive", "Grille de vérification en quatre points"],
         "steps": ["4 min : lecture individuelle", "10 min : repérage et classement en sous-groupe", "5 min : décision et argumentation",
                   "6 min : correction collective"],
         "expected_output": "Un tableau listant chaque affirmation à vérifier, le point de la grille concerné et la décision finale.",
         "restitution": "Un rapporteur par groupe présente sa décision ; le formateur projette le corrigé.",
         "debrief": "Quelles affirmations vous ont semblé vraies au premier regard ? Qu'est-ce qui les rendait crédibles ?",
         "key_takeaways": ["Plus une affirmation est précise et non sourcée, plus elle doit être vérifiée."],
         "success_criteria": ["Au moins 4 des 5 affirmations problématiques sont repérées.", "La décision est cohérente avec le niveau de risque."]}],
        "cases": [
            {"id": "C1", "title": "Le courriel client à envoyer avant midi",
             "context": "Atelier Morel (entreprise fictive) fabrique du mobilier de bureau. Un client important réclame une réponse sur un retard de livraison.",
             "company": "Atelier Morel, entreprise fictive de 45 salariés",
             "characters": ["Karim Benali, assistant de direction (personnage fictif)", "Claire Martin, directrice commerciale (personnage fictif)"],
             "problem": "Karim a fait rédiger par l'IA un courriel qui annonce une nouvelle date de livraison et cite une clause du contrat. Claire veut l'envoyer immédiatement.",
             "data": ["Le courriel mentionne « l'article 7.2 de nos conditions générales » : Karim ne l'a pas vérifié.",
                      "La date de livraison proposée n'a pas été confirmée par l'atelier.", "Il est 11 h 40."],
             "constraints": ["Réponse attendue par le client avant midi", "Claire n'aime pas être retardée"],
             "goal": "Obtenir 10 minutes pour vérifier la clause et la date avant l'envoi.",
             "participant_instruction": "Jouez la scène pendant 5 minutes. L'observateur remplit la grille.",
             "deliverable": "Décision partagée : envoyer, corriger ou différer, avec justification.",
             "steps": ["Préparation (1 min)", "Jeu (5 min)", "Retour de l'observateur (3 min)"],
             "solution": ["Arguments attendus : la clause citée peut ne pas exister ou ne pas dire cela (risque d'hallucination).",
                          "Une date non confirmée engage l'entreprise : appel de 2 minutes à l'atelier.",
                          "Proposer une alternative : envoyer un accusé de réception immédiat, la réponse détaillée à 12 h 15."],
             "debrief": "Faire émerger la solution intermédiaire : répondre vite sans s'engager sur des éléments non vérifiés.",
             "evaluation_criteria": ["Cite la clause et la date comme points à vérifier", "Propose une alternative qui respecte le délai",
                                     "Reste calme et factuel face à l'objection"],
             "levels": [{"level": "découverte", "variation": "Le manager accepte après un argument précis."},
                        {"level": "expert", "variation": "Le manager refuse deux fois ; il faut proposer une alternative.",
                         "extra_constraints": ["Le client a déjà relancé une fois"]}],
             "roles": ["Collaborateur : obtenir le temps de vérifier sans bloquer la relation client.",
                       "Manager pressé : objecte « l'IA ne se trompe pas sur ce genre de chose » puis « on n'a pas le temps ».",
                       "Observateur : note les arguments, le ton et la solution proposée."]},
            {"id": "C2", "title": "La note de synthèse trop belle pour être vraie",
             "context": "Novalis Services (entreprise fictive) prépare un comité de direction sur le télétravail.",
             "company": "Novalis Services, entreprise fictive de services, 120 salariés",
             "characters": ["Sophie Lambert, responsable RH (personnage fictif)"],
             "problem": "Sophie a demandé à l'IA une note de synthèse sur le télétravail. La note est fluide, chiffrée, et doit partir au comité dans une heure.",
             "data": ["La note cite un pourcentage de gain de productivité « selon une étude de 2023 » sans nom d'auteur.",
                      "Elle mentionne une obligation légale précise avec un numéro d'article.",
                      "Elle cite une phrase attribuée à un dirigeant d'une grande entreprise.",
                      "Elle intègre les noms et absences de trois salariés copiés depuis un tableau RH.",
                      "Elle conclut par une recommandation générale de bon sens."],
             "constraints": ["Envoi au comité dans une heure", "Pas d'accès à un juriste aujourd'hui"],
             "goal": "Décider ce qui peut être envoyé, ce qui doit être corrigé et ce qui doit être retiré.",
             "participant_instruction": "En sous-groupe, appliquez la grille en quatre points à chaque affirmation, puis décidez.",
             "deliverable": "Tableau : affirmation, point de la grille, action (garder, vérifier, retirer), et décision globale.",
             "steps": ["Lecture", "Repérage des affirmations", "Classement avec la grille", "Décision argumentée"],
             "solution": ["Pourcentage « selon une étude » : source introuvable, à retirer ou à remplacer par une source vérifiée.",
                          "Numéro d'article de loi : à vérifier sur une source officielle avant toute diffusion.",
                          "Citation attribuée : invérifiable, à supprimer.",
                          "Noms et absences de salariés : données personnelles, à retirer immédiatement ; rappeler la règle d'usage.",
                          "Recommandation générale : peut être conservée après relecture.",
                          "Décision attendue : corriger avant envoi ; ne jamais transmettre la version actuelle."],
             "debrief": "Les éléments les plus précis étaient les plus risqués. La présence de données personnelles est un problème indépendant de l'exactitude.",
             "evaluation_criteria": ["4 affirmations sur 5 correctement classées", "Les données personnelles sont repérées",
                                     "La décision finale est « corriger avant envoi »"],
             "levels": [{"level": "découverte", "variation": "Les affirmations à vérifier sont surlignées."},
                        {"level": "expert", "variation": "La note fait deux pages et contient une erreur de calcul en plus.",
                         "extra_constraints": ["Proposer la version corrigée du paragraphe chiffré"]}],
             "roles": []}]},
    "S4": {"activities": [{
        "id": "A4", "title": "Atelier : ma fiche d'usage récurrent",
        "goal": "Construire et tester un prompt modèle pour une tâche récurrente de son poste.",
        "organisation": "Travail individuel, puis test croisé en binôme.",
        "instruction": ("Choisissez une tâche que vous faites au moins une fois par semaine (compte rendu, réponse type, synthèse, planning). "
                        "Remplissez la fiche d'usage : tâche, gain attendu, prompt modèle en cinq éléments avec des zones à compléter, "
                        "règle de vérification. Testez le prompt sur un exemple fictif, puis faites-le tester par votre binôme. Durée : 30 minutes."),
        "materials": ["Fiche d'usage vierge", "Matrice gain / risque", "Exemples de tâches"],
        "steps": ["5 min : choix de la tâche avec la matrice gain / risque", "10 min : rédaction du prompt modèle",
                  "8 min : test sur un exemple fictif et ajustement", "7 min : test croisé par le binôme et retour"],
        "expected_output": "Une fiche d'usage complète et testée, réutilisable dès le lendemain.",
        "restitution": "Tour de table : chaque participant annonce sa tâche et le gain de temps qu'il espère.",
        "debrief": "Le prompt a-t-il fonctionné pour votre binôme sans explication ? Si non, quel contexte manquait ?",
        "key_takeaways": ["Un bon prompt modèle fonctionne pour quelqu'un d'autre que son auteur."],
        "success_criteria": ["La tâche est récurrente et à faible risque.", "Le prompt modèle contient les cinq éléments.",
                             "Une règle de vérification est écrite.", "Le binôme obtient un résultat utilisable."]}], "cases": []},
    "S5": {"activities": [{
        "id": "A5", "title": "Plan d'action individuel",
        "goal": "S'engager sur une première utilisation datée de sa fiche d'usage.",
        "organisation": "Individuel, puis annonce au groupe.",
        "instruction": ("Complétez votre plan d'action : la date de votre premier usage de la fiche dans les 7 jours, l'indicateur "
                        "de gain de temps que vous suivrez et la personne avec qui vous partagerez le prompt."),
        "materials": ["Plan d'action du livret participant"],
        "steps": ["2 min : présentation de la trame", "6 min : rédaction", "2 min : annonce au groupe"],
        "expected_output": "Un plan d'action daté avec un indicateur.",
        "restitution": "Chacun annonce sa première action et sa date.",
        "debrief": "Rappeler le quiz de réactivation envoyé à J+7.",
        "key_takeaways": ["Une action datée et mesurée."],
        "success_criteria": ["Date sous 7 jours", "Indicateur chiffrable", "Personne de partage identifiée"]}], "cases": []},
    "S1": {"activities": [], "cases": []},
}


def _n(script, key_points=(), questions=(), answers=(), pitfalls=(), transition="", examples=(), intro=""):
    return {"script": script, "introduction": intro, "key_points": list(key_points), "examples": list(examples),
            "questions": list(questions), "expected_answers": list(answers), "pitfalls": list(pitfalls), "transition": transition}


SLIDES = {
    "S1": [
        {"id": "S1-1", "title": "Gagner du temps avec l'IA générative", "subtitle": "Des prompts fiables pour managers · demi-journée",
         "visual": "Couverture aux couleurs Mind Impact",
         "notes": _n("Bienvenue. En trois heures et demie, vous allez repartir avec une méthode, un réflexe de vérification et un usage prêt à servir dès demain. Je vous propose de travailler sur vos situations réelles, avec des documents fictifs.",
                     ["Présentation du formateur en 30 secondes", "Horaires et pause"], transition="Voyons comment s'organise la demi-journée.")},
        {"id": "S1-2", "title": "Notre demi-journée", "items": ["09:00 Vos usages et vos attentes", "09:15 Le prompt en cinq éléments",
                                                              "10:00 Vérifier avant de diffuser", "11:25 Mon premier usage récurrent",
                                                              "12:10 Évaluation et plan d'action"],
         "visual": "Frise horaire",
         "notes": _n("Trois blocs de pratique, chacun avec un livrable concret. Les deux tiers du temps, vous serez en train de faire.",
                     ["Insister sur la part de pratique"], transition="Voici ce que vous saurez faire en sortant.")},
        {"id": "S1-3", "title": "À midi trente, vous saurez", "items": [
            "Rédiger un prompt structuré qui produit un livrable exploitable du premier coup",
            "Vérifier la fiabilité d'une réponse générée avant de l'utiliser",
            "Intégrer l'IA dans une tâche récurrente de votre poste"],
         "notes": _n("Chaque objectif sera pratiqué puis évalué. Lequel compte le plus pour vous aujourd'hui ?",
                     questions=["Lequel de ces trois objectifs vous serait utile dès cette semaine ?"],
                     transition="Avant de commencer, faisons le point sur vos usages.")},
        {"id": "S1-4", "title": "Où en êtes-vous ?", "items": ["Pour quelle tâche avez-vous déjà utilisé l'IA, et avec quel résultat ?",
                                                              "Ce qui vous a fait gagner du temps", "Ce qui vous a fait perdre du temps"],
         "instruction": "Questionnaire diagnostique (5 min), puis tour de table : une réussite, une déception.",
         "notes": _n("Je vous laisse 5 minutes pour le questionnaire, puis chacun partage une réussite et une déception avec l'IA. Je note tout au paperboard : nous y reviendrons.",
                     questions=["Quelle réponse de l'IA vous a déjà surpris, en bien ou en mal ?"],
                     answers=["Réponses vagues, informations fausses, gain de temps sur les courriels : les rattacher aux trois séquences."],
                     pitfalls=["Laisser le tour de table s'éterniser : une phrase par personne.",
                               "Annoncer la règle : aucune donnée personnelle réelle dans les exercices."],
                     transition="Vos déceptions viennent souvent de la consigne donnée. Commençons par là.")},
    ],
    "S2": [
        {"id": "S2-1", "title": "Le prompt en cinq éléments", "subtitle": "45 min · pratique guidée",
         "items": ["Obtenir le bon livrable du premier coup", "Arrêter de reformuler dix fois"],
         "notes": _n("Objectif de la séquence : écrire une consigne qui donne un résultat utilisable du premier coup.",
                     questions=["Combien de fois reformulez-vous en moyenne une demande à l'IA ?"], transition="Voici la méthode.")},
        {"id": "S2-2", "title": "Cinq éléments pour une consigne complète",
         "items": ["Rôle : qui l'IA doit incarner", "Contexte : la situation et le public visé", "Tâche : ce qu'il faut produire, précisément",
                   "Format : longueur, structure, ton", "Critères : ce qui rend le résultat bon"],
         "visual": "Processus en cinq chevrons", "nature": "pedagogique",
         "notes": _n("Je déroule les cinq éléments sur un exemple : la réponse à un client mécontent. Sans contexte, l'IA écrit une lettre générique. Avec le contexte et le format, elle écrit votre lettre.",
                     ["Le contexte est l'élément le plus souvent oublié", "Le format évite la réécriture"],
                     examples=["Rôle : « Tu es assistant de direction dans une PME de 40 salariés. »",
                               "Format : « Dix lignes maximum, ton cordial, une proposition concrète. »"],
                     questions=["Lequel de ces éléments oubliez-vous le plus souvent ?"],
                     answers=["Le contexte et les critères, dans la grande majorité des cas observés en séance."],
                     pitfalls=["Présenter la méthode comme une recette magique : c'est une check-list."],
                     transition="À vous de jouer sur un vrai cas.")},
        {"id": "S2-3", "title": "Atelier : du prompt vague au prompt structuré",
         "instruction": "Comparez la réponse obtenue avec un prompt vague et avec un prompt en cinq éléments. Livrable : votre prompt final.",
         "items": ["Essai avec un prompt vague", "Prompt en cinq éléments", "Une itération", "Mise en commun"],
         "notes": _n("Lancer l'atelier : distribuer la fiche A1, vérifier que chaque binôme a un poste. Passer dans les groupes pour repérer trois bons exemples à projeter.",
                     ["Faire comparer les deux réponses côte à côte"], pitfalls=["Laisser un binôme bloqué sur l'accès à l'outil : prévoir un poste de secours."],
                     transition="Un bon prompt donne une belle réponse. Mais une belle réponse est-elle juste ?")},
    ],
    "S3": [
        {"id": "S3-1", "title": "Vérifier avant de diffuser", "subtitle": "70 min · analyse et mise en situation",
         "items": ["Repérer ce qui doit être vérifié", "Décider selon le niveau de risque"],
         "notes": _n("L'IA écrit bien, ce qui rend ses erreurs difficiles à voir. Cette séquence installe un réflexe.",
                     transition="Commençons par comprendre pourquoi l'IA se trompe.")},
        {"id": "S3-2", "title": "Pourquoi une réponse convaincante peut être fausse",
         "items": ["L'IA prédit un texte plausible, elle ne consulte pas une base de vérités",
                   "Une hallucination est une affirmation inventée présentée avec assurance",
                   "Chiffres, dates, noms, citations et références sont les plus exposés",
                   "Les données personnelles saisies peuvent sortir de votre contrôle"],
         "notes": _n("Expliquer simplement : le modèle produit la suite de texte la plus probable. Il peut donc inventer une référence qui a l'air vraie. Ce n'est pas un bug ponctuel, c'est son fonctionnement.",
                     ["Ne pas diaboliser l'outil : il reste très utile pour la forme, la structure, les premières versions"],
                     questions=["Avez-vous déjà repéré une information inventée par l'IA ?"],
                     pitfalls=["Citer des taux d'erreur chiffrés sans source : rester qualitatif."],
                     transition="Comment décider jusqu'où vérifier ?")},
        {"id": "S3-3", "title": "Jusqu'où vérifier ? Le risque décide",
         "axis_labels": ["Diffusion (interne → externe)", "Enjeu de l'erreur"],
         "quadrants": [{"title": "Vérification complète", "text": "Contrat, client, juridique, chiffres publiés"},
                       {"title": "Vérification ciblée", "text": "Note au comité, procédure interne"},
                       {"title": "Relecture rapide", "text": "Courriel externe de courtoisie"},
                       {"title": "Usage libre", "text": "Brouillon personnel, idées, reformulation"}],
         "instruction": "Placez trois de vos usages dans la matrice.",
         "notes": _n("Plus la diffusion est large et l'enjeu élevé, plus la vérification doit être complète. Faire placer trois usages par participant.",
                     answers=["Un compte rendu interne : vérification ciblée des décisions et échéances."],
                     transition="Mettons-nous en situation de devoir défendre une vérification.")},
        {"id": "S3-4", "title": "Mise en situation : défendre une vérification",
         "instruction": "En trinôme : obtenez de votre manager le temps de vérifier un courriel rédigé par l'IA. 5 min par jeu, deux rotations.",
         "items": ["Lecture de la fiche C1", "Jeu 1 et retour", "Jeu 2 avec rotation", "Débrief"], "nature": "fiction",
         "notes": _n("Distribuer la fiche C1 et la grille d'observation. Rappeler que l'observateur décrit des faits, sans juger.",
                     pitfalls=["Laisser le manager céder trop vite : lui demander de tenir l'objection deux fois."],
                     transition="Passons maintenant à l'analyse d'un document complet.")},
        {"id": "S3-5", "title": "Étude de cas : la note trop belle pour être vraie",
         "instruction": "Repérez les affirmations à vérifier dans la note du cas C2, classez-les, puis décidez : utiliser, corriger ou écarter.",
         "items": ["Lecture individuelle", "Repérage en sous-groupe", "Décision argumentée", "Correction collective"], "nature": "fiction",
         "notes": _n("Le cas contient cinq pièges, dont une donnée personnelle. Ne pas les révéler avant la correction.",
                     answers=["Étude non sourcée, article de loi, citation, données de salariés, recommandation générale (seule à garder)."],
                     transition="Vérifions ce que vous avez retenu.")},
        {"id": "S3-6", "title": "Quiz : que vérifier en premier ?",
         "items": ["Une note générée par l'IA cite « une étude de 2023 » avec un pourcentage précis. Que faites-vous ?"],
         "options": ["Je la garde : l'IA cite une date, c'est donc sourcé", "Je cherche l'étude ; introuvable, je retire le chiffre",
                     "Je remplace le chiffre par un chiffre proche, plus prudent"], "correct": [1],
         "notes": _n("Vote à main levée. Expliquer : une date n'est pas une source. Modifier le chiffre sans source revient à inventer à son tour.",
                     answers=["Réponse B."], transition="Place à votre propre usage.")},
    ],
    "S4": [
        {"id": "S4-1", "title": "Mon premier usage récurrent", "subtitle": "45 min · construction individuelle",
         "items": ["Une tâche fréquente, un prompt modèle, une règle de contrôle"],
         "notes": _n("C'est ici que la formation devient utile lundi matin : chacun construit son propre usage.", transition="Comment choisir la bonne tâche ?")},
        {"id": "S4-2", "title": "Choisir la bonne tâche",
         "table": [["Tâche", "Fréquence", "Gain potentiel", "Risque", "Bon candidat ?"],
                   ["Compte rendu de réunion d'équipe", "Hebdomadaire", "Élevé", "Faible", "Oui"],
                   ["Réponse type à une demande fournisseur", "Quotidienne", "Moyen", "Faible", "Oui"],
                   ["Courrier de rupture de contrat", "Rare", "Faible", "Élevé", "Non"],
                   ["Synthèse d'entretiens annuels", "Annuelle", "Moyen", "Élevé (données personnelles)", "Non"]],
         "nature": "exemple",
         "notes": _n("Les bons candidats sont fréquents, chronophages et peu risqués. Les tâches qui engagent juridiquement ou manipulent des données personnelles restent hors du champ de ce premier usage.",
                     questions=["Quelle tâche de votre semaine coche les trois critères ?"], transition="Construisons votre fiche.")},
        {"id": "S4-3", "title": "Atelier : ma fiche d'usage récurrent",
         "instruction": "Remplissez votre fiche d'usage, testez le prompt, puis faites-le tester par votre binôme.",
         "items": ["Choisir la tâche", "Rédiger le prompt modèle", "Tester et ajuster", "Test croisé"],
         "notes": _n("Circuler et vérifier la présence d'une règle de vérification sur chaque fiche. C'est l'élément le plus souvent oublié.",
                     pitfalls=["Accepter une tâche à risque élevé : réorienter vers une tâche plus simple pour ce premier usage."],
                     transition="Faisons le bilan.")},
    ],
    "S5": [
        {"id": "S5-1", "title": "Ce que nous retenons", "items": ["Je donne un rôle, un contexte, une tâche, un format et des critères",
                                                                 "Je vérifie chiffres, noms, dates et références avant de diffuser",
                                                                 "Je ne saisis aucune donnée personnelle dans un outil non validé",
                                                                 "J'utilise ma fiche d'usage dès cette semaine"],
         "notes": _n("Demander à trois participants leur idée principale avant d'afficher la synthèse.", transition="Place à l'évaluation finale.")},
        {"id": "S5-2", "title": "Évaluation finale", "items": ["Questionnaire individuel : 15 minutes"],
         "instruction": "Répondez individuellement. Seuil de réussite : 70 %.",
         "notes": _n("Distribuer l'évaluation finale. Corriger collectivement les deux questions les plus manquées.", transition="Dernière étape : votre engagement.")},
        {"id": "S5-3", "title": "Mon plan d'action", "instruction": "Datez votre premier usage, choisissez votre indicateur et la personne avec qui partager.",
         "items": ["Première utilisation sous 7 jours", "Indicateur : minutes gagnées par semaine", "Partage du prompt avec un collègue"],
         "notes": _n("Chacun annonce sa date à voix haute : l'engagement public augmente le passage à l'acte.", transition="Merci.")},
        {"id": "S5-4", "title": "Merci", "subtitle": "Votre première fiche d'usage sert dès lundi.",
         "items": ["Quiz de réactivation envoyé à J+7"],
         "notes": _n("Remercier, recueillir le questionnaire à chaud, annoncer le quiz J+7 et le point J+30.")},
    ],
}

EVALS = {
    "diagnostic": [
        {"type": "qcm", "text": "Quelle information améliore le plus une réponse de l'IA ?", "objective_id": "O1",
         "options": ["Une formulation très polie", "Le contexte de la demande et le format attendu", "Une demande très courte"], "correct": [1],
         "explanation": "Le contexte et le format orientent la réponse bien plus que la tournure."},
        {"type": "vrai_faux", "text": "Si l'IA cite une source avec un titre et une date, l'information est fiable.", "objective_id": "O2",
         "options": ["Vrai", "Faux"], "correct": [1], "explanation": "L'IA peut inventer des références d'apparence crédible."},
        {"type": "qcm", "text": "Peut-on coller un tableau contenant les noms et absences de salariés dans un assistant d'IA grand public ?", "objective_id": "O2",
         "options": ["Oui, si on supprime le tableau ensuite", "Non, sauf outil validé par l'entreprise et cadre prévu", "Oui, c'est sans risque"], "correct": [1],
         "explanation": "Ce sont des données personnelles : seul un outil et un cadre validés par l'entreprise le permettent."},
        {"type": "qcm", "text": "Quelle tâche est la meilleure candidate pour un premier usage de l'IA ?", "objective_id": "O3",
         "options": ["Un courrier de licenciement", "Le compte rendu hebdomadaire de réunion d'équipe", "La négociation annuelle d'un contrat"], "correct": [1],
         "explanation": "Fréquente, chronophage et peu risquée."}],
    "final": [
        {"type": "qcm_multiple", "text": "Quels éléments font partie d'un prompt structuré ? (plusieurs réponses)", "objective_id": "O1",
         "options": ["Le rôle attribué à l'IA", "Le contexte", "Le format attendu", "Le nom de l'outil utilisé"], "correct": [0, 1, 2], "points": 2,
         "explanation": "Rôle, contexte, tâche, format et critères. Le nom de l'outil n'améliore pas la réponse."},
        {"type": "ouverte", "text": "Réécrivez ce prompt pour obtenir un livrable exploitable : « Fais-moi un mail pour le client en retard. »",
         "objective_id": "O1", "points": 4,
         "expected_answer": "Rôle (assistant commercial d'une PME), contexte (client, retard, cause, nouvelle date confirmée), tâche (courriel d'excuse avec solution), format (10 lignes, ton cordial), critères (pas d'engagement non validé).",
         "explanation": "1 point par élément présent et pertinent, dans la limite de 4."},
        {"type": "qcm", "text": "La première réponse de l'IA est trop longue et trop formelle. Que faites-vous ?", "objective_id": "O1",
         "options": ["Je la réécris moi-même", "Je précise le format et le ton dans une nouvelle consigne", "Je change d'outil"], "correct": [1], "points": 1,
         "explanation": "On corrige la consigne plutôt que la réponse."},
        {"type": "qcm", "text": "Qu'est-ce qu'une hallucination de l'IA ?", "objective_id": "O2",
         "options": ["Un bug qui fait planter l'outil", "Une information inventée présentée avec assurance", "Une réponse volontairement fausse"], "correct": [1], "points": 1,
         "explanation": "Le modèle produit un texte plausible, sans garantie d'exactitude ni intention de tromper."},
        {"type": "ouverte", "text": "Une note générée par l'IA, destinée au comité de direction, cite un article de loi et un pourcentage « selon une étude ». Décrivez votre démarche avant envoi.",
         "objective_id": "O2", "points": 4,
         "expected_answer": "Identifier les deux affirmations à risque ; vérifier l'article sur une source officielle ; rechercher l'étude ; retirer le chiffre si introuvable ; décider : corriger avant envoi.",
         "explanation": "Barème : repérage (1), vérification de l'article (1), traitement du chiffre (1), décision argumentée (1)."},
        {"type": "qcm", "text": "Quel usage demande la vérification la plus complète ?", "objective_id": "O2",
         "options": ["Un brouillon d'idées personnelles", "Une réponse à un client citant une clause contractuelle", "Une reformulation de ses propres notes"], "correct": [1], "points": 1,
         "explanation": "Diffusion externe et enjeu contractuel : vérification complète."},
        {"type": "ouverte", "text": "Présentez votre fiche d'usage : tâche choisie, raison du choix, règle de vérification associée.", "objective_id": "O3", "points": 4,
         "expected_answer": "Tâche récurrente et peu risquée, justifiée par la fréquence et le gain ; prompt modèle en cinq éléments ; règle de vérification explicite.",
         "explanation": "Barème : pertinence de la tâche (1), justification (1), prompt modèle (1), règle de vérification (1)."},
        {"type": "qcm", "text": "Pourquoi faire tester son prompt modèle par un collègue ?", "objective_id": "O3",
         "options": ["Pour vérifier qu'il fonctionne sans explication de son auteur", "Pour partager la responsabilité", "Ce n'est pas utile"], "correct": [0], "points": 1,
         "explanation": "Un prompt réutilisable doit contenir tout le contexte nécessaire."}],
    "grading": ["Questions fermées : points indiqués, aucun point partiel sauf QCM multiple (1 point si deux bonnes réponses sur trois).",
                "Questions ouvertes : barème détaillé dans l'explication de chaque question."],
    "pass_threshold": 70,
}

DOCS = {
    "memo": [
        {"title": "Mon prompt en cinq éléments", "points": ["Rôle : « Tu es… »", "Contexte : situation, public, contraintes",
                                                             "Tâche : le livrable précis", "Format : longueur, structure, ton",
                                                             "Critères : ce qui rend le résultat bon"]},
        {"title": "Mon réflexe de vérification", "points": ["Je vérifie chiffres, noms, dates, références et citations",
                                                            "Une référence introuvable est retirée, jamais remplacée au hasard",
                                                            "Plus la diffusion est large, plus je vérifie"]},
        {"title": "Ma règle données", "points": ["Aucune donnée personnelle dans un outil non validé par l'entreprise",
                                                  "J'anonymise mes exemples avant de les soumettre"]},
        {"title": "Mon usage récurrent", "points": ["Une tâche fréquente et peu risquée", "Un prompt modèle testé par un collègue",
                                                     "Une règle de vérification écrite"]}],
    "glossary": [["Prompt", "Consigne rédigée pour obtenir une réponse d'un assistant d'IA."],
                 ["Hallucination", "Information inventée par l'IA et présentée comme exacte."],
                 ["Itération", "Nouvelle consigne qui corrige ou précise la précédente."],
                 ["Prompt modèle", "Consigne réutilisable comportant des zones à compléter."],
                 ["Données personnelles", "Toute information permettant d'identifier directement ou indirectement une personne."]],
    "roadmap": [{"horizon": "J+7", "action": "Utiliser sa fiche d'usage au moins deux fois sur la tâche choisie.", "indicator": "Deux utilisations notées, temps passé comparé à avant."},
                {"horizon": "J+30", "action": "Partager son prompt modèle avec un collègue et recueillir son retour.", "indicator": "Un collègue l'utilise sans aide."},
                {"horizon": "J+60", "action": "Ajouter un deuxième usage récurrent avec sa règle de vérification.", "indicator": "Deuxième fiche d'usage testée."},
                {"horizon": "J+90", "action": "Faire le bilan en réunion d'équipe : gains et erreurs évitées.", "indicator": "Minutes gagnées par semaine, estimées par chacun."}],
}


def _ids(prompt: str, pattern: str) -> list[str]:
    return re.findall(r'"id": "(' + pattern + r')"', prompt)


class DemoProvider:
    """Fournisseur simulé : répond aux prompts du studio avec le contenu ci-dessus."""
    name = "demonstration"
    model = "contenu-demo"

    def complete(self, system: str, prompt: str, params: GenerationParams) -> LLMResponse:
        head = prompt.splitlines()[0]
        seq = re.search(r"séquence (S\d+)", head)
        if "analyse du besoin" in head:
            data = PLAN
        elif "activités et cas" in head:
            from demo.demo_extra import BANK, FACILITATOR
            base = ACTIVITIES.get(seq.group(1), {"activities": [], "cases": []})
            known = {c["id"]: {**c, "facilitator": FACILITATOR.get(c["id"], {})} for c in base["cases"]}
            known.update(BANK)
            data = {"activities": base["activities"], "cases": [known[i] for i in _ids(prompt, r"C\d+") if i in known]}
        elif "QCM de validation" in head:
            from demo.demo_extra import QCM
            oid = re.search(r"objectif (O\d+)", head).group(1)
            n = int(re.search(r"exactement (\d+) questions", prompt).group(1))
            data = {"questions": QCM[oid][:n]}
        elif "fiches mémo" in head:
            from demo.demo_extra import CARDS
            data = {"cards": CARDS}
        elif "diapositives" in head:
            wanted = re.findall(r'"id": "(S\d+-\d+)"', prompt.split("Diapositives à produire")[1].split("```")[1])
            data = {"slides": [s for s in SLIDES[seq.group(1)] if s["id"] in wanted]}
        elif "évaluations" in head:
            data = EVALS
        else:
            data = DOCS
        text = json.dumps(data, ensure_ascii=False)
        return LLMResponse(text=text, input_tokens=len(prompt) // 4, output_tokens=len(text) // 4, model=self.model)


def build_demo_project(export: bool = False):
    p = new_project_from_inputs("Démonstration : prompts fiables pour managers", DEMO_INPUTS, generator="llm")
    tpl = load_template(p.template)
    tracker = UsageTracker(prices={}, log_path=store.log_path(p.id))
    gen = LLMGenerator(DemoProvider(), tracker, GenerationParams(), organisation=tpl.organisation,
                       slogan=tpl.slogan, banned=tpl.banned)
    pl = Pipeline(p, generator=gen)
    p.course.meta.provider, p.course.meta.model = DemoProvider.name, DemoProvider.model
    pl.plan()
    pl.produce()
    if export:
        pl.export()
    return store.load(p.id)
