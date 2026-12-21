Regels voor elk project. Uit `werkkader`, blok "alle". Niet hier aanpassen: een wijziging komt als voorstel op `werkkader`.

- Taal: Nederlands. Geen em-dashes in code of docs.
- Tijden in Belgische tijd (Europe/Brussels), nooit UTC. Tijden uit een API reken je om.
- Geen namen van gezinsleden of klanten, en geen adres: gebruik de rol. De pre-commit-hook houdt een commit met een verboden naam tegen.
- Vragen aan de eigenaar in gewone tekst, geen keuzevensters.
- Onduidelijke vraag of plan: grill tot elke tak beantwoord is, voor je bouwt.
- Tickets zijn GitHub-issues met de triage-labels (`needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`).
- Einde van een sessie: de handoff overschrijven. Kort, verwijst naar paden, herhaalt niets, geen sleutels.
- Een ADR alleen als een beslissing moeilijk terug te draaien is, zonder context verrast en een echte afweging was. Mist één van de drie: geen ADR.
- Afronden in git: commit op de eigen branch, rebase op `origin/main`, fast-forward merge. Nooit force-push.
- Elke werf heeft een eigen werkplek.
- Caveman standaard aan: laad bij het begin van elke sessie de skill `caveman` en antwoord in die stijl, tot de eigenaar "stop caveman" of "normal mode" zegt. De taal blijft die van het project.
