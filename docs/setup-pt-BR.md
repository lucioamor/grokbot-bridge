# Grok Bot Bridge conversation guide

[English](#english) · [Português](#português)

## English

Start in Codex, Claude Code, Grok Build, Antigravity or Devin CLI in any project. You can ask the agent to install the bridge before the plugin is available. You’ll need a [Grok Bot routine with a webhook trigger](https://docs.grok.com/grok-bot/routine-triggers) and private Google Drive access.

### 1. Ask your agent to install the bridge

```text
Set up https://github.com/lucioamor/grokbot-bridge for my user account
in the installed clients. Use plugins for Codex and Claude Code.
For Grok Build, Antigravity and Devin CLI use scripts/install_skills.py
with only the corresponding installed clients listed in the README.

Read README.md and SECURITY.md. Verify any existing checkout and its
origin. If needed, clone into a permanent directory outside this project.
Preserve local changes. Check Python 3.11+, the CLIs and marketplaces.
Check installed versions before updating anything.

On Windows with both plugin clients, use PowerShell 7 and scripts/install.ps1.
Otherwise follow the individual instructions in the README.

Check webhook configuration privately. Never display credentials or ask
me to put them in chat. Verify the intended Drive account and folders.
Walk me through any missing steps, then resume validation.

Run offline tests and dry runs. Verify installed versions, activation
and skill discovery outside the checkout. Report what you could verify.
Do not call the webhook, upload files or change sharing during setup.
```

### 2. Connect your accounts once

| Where | What to do |
| --- | --- |
| Google Drive | Create or reuse a private `!Grok Bot` folder with two direct subfolders, `uploads` and `outbox`. |
| Grok Bot routine | Enable the webhook, give the bot access to read uploads and write replies, merge the [instruction block](automation-instruction.md) into the existing rules and save. |
| Credentials | Set `GROKBOT_WEBHOOK_URL` and `GROKBOT_WEBHOOK_KEY` privately using the [masked prompts](../README.md#credentials). Enter the token without the Bearer prefix. |
| Each client | Connect the correct Drive account or ask your agent to configure [local sync](../README.md#how-replies-work) for reading. Attachments require a connector that can upload and return a private link. |

Windows user variables persist across sessions. The terminal examples in the README apply only to that session and processes started from it. Keep the checkout in place.

### 3. Check the setup without sending anything

Start a new session in a different folder and ask each client the same question.

> Is Grok Bot Bridge enabled? Check Drive for replies and tasks for me. Do not send anything or execute tasks.

An empty inbox is normal on first use. If access fails, ask which account, folder or permission is missing. Offline checks cannot confirm webhook delivery.

### 4. Try one live handoff

The first message authorizes a real request and may consume automation quota.

> **In Claude Code** — Send Grok Bot one test without attachments. Ask it to reply PONG in chat and save the final reply in the outbox using the request ID.

> **In Codex** — Check Grok’s reply to my Claude Code test. Show the answer and which client sent the request. Do not resend.

HTTP 200 means the webhook accepted the request. Look for a final reply in Drive. If it takes time, check the bot chat and Drive sync before considering another send. Switch clients to test the reverse direction with a separately authorized request.

### 5. Continue the conversation

| Ask | Expected behavior |
| --- | --- |
| “Ask Grok for the top three risks in this strategy.” | Identify the strategy and send only the necessary context. Clarify ambiguous versions first. |
| “Send this file to Grok for review.” | Identify the file, upload privately and use its Drive link. Stop if the upload fails. |
| “Has Grok replied?” | Distinguish progress, questions and final answers. |
| “List pending Grok requests.” | Check all sources. Report failures and uncertain deliveries separately. |
| “Find the Grok research I requested in Claude Code and summarize it here.” | Match by topic and source. Show candidates if several fit. |
| “Does Grok have any work for me?” | Summarize tasks for this client and wait for approval. |

You can also ask Grok Bot directly in its chat.

> Leave a task for Codex in the outbox with the goal, constraints and expected result. Do not execute the task.

Then ask Codex what arrived. Checks happen on demand. The bridge shares operation metadata and replies without copying private chat transcripts.

### Troubleshoot by chat

> Diagnose the bridge without sending anything. Check the installed version, marketplace, skill path, shared history, Drive account and outbox access. Preserve files and permissions. Keep credentials private.

[Manual setup](../README.md#setup) · [Agent protocol](protocol.md) · [Security](../SECURITY.md)

---

## Português

**Como instalar e usar o Grok Bot Bridge por conversa**

Abra o Codex, Claude Code, Grok Build, Antigravity ou Devin CLI em qualquer projeto. Você pode começar mesmo sem a extensão instalada. Para o fluxo completo, você precisa de uma [rotina do Grok Bot com gatilho de webhook](https://docs.grok.com/grok-bot/routine-triggers) e acesso ao Google Drive.

## 1. Cole esta mensagem no agente

```text
Instale e configure o https://github.com/lucioamor/grokbot-bridge
para o meu usuário nos clientes disponíveis. Use os plugins para Codex e Claude Code.
Para Grok Build, Antigravity e Devin CLI, use scripts/install_skills.py
somente com os clientes instalados, conforme o README.

Leia o README e o SECURITY.md. Procure uma instalação anterior e confira
a origem. Se precisar clonar, use uma pasta permanente fora do projeto
atual. Preserve minhas alterações. Verifique Python 3.11+, as CLIs e os
marketplaces. Se já estiver instalado, confira a versão antes de atualizar.

No Windows com Codex e Claude Code, use PowerShell 7 e scripts/install.ps1.
Nos demais casos, siga a instalação individual do README.

Confira a configuração do webhook sem mostrar os valores nem me pedir
segredos pelo chat. Verifique a conta do Drive e as pastas da ponte.
Se faltar algo, guie-me pelo passo exato e depois retome a validação.

Rode os testes locais e os dry-runs. Confira versões, ativação e descoberta
das skills fora do repositório. Diga o que foi comprovado e o que falta.
Não acione o webhook, não envie arquivos nem altere compartilhamentos.
```

## 2. Conecte o bot uma vez

O agente pode conferir a instalação local. Estes passos dependem do acesso às suas contas.

| Onde | O que conferir |
| --- | --- |
| Google Drive | Na conta escolhida, crie ou reutilize a pasta privada `!Grok Bot` com as subpastas `uploads` e `outbox`. |
| Rotina do Grok Bot | Habilite o webhook, permita que o bot leia anexos e grave respostas e incorpore o [bloco de instruções](automation-instruction.md) às regras existentes. Salve a automação. |
| Credenciais | Configure `GROKBOT_WEBHOOK_URL` e `GROKBOT_WEBHOOK_KEY` em privado. Use só o token, sem o prefixo Bearer. Veja os [comandos com entrada oculta](../README.md#credentials). |
| Cada cliente | Conecte a conta correta do Drive em cada cliente. Para receber por uma pasta sincronizada, peça ao agente que configure o [drive.json privado](../README.md#how-replies-work). Para enviar anexos, o conector precisa conseguir fazer upload e devolver um link privado. |

No Windows, as variáveis do usuário funcionam entre sessões. Os exemplos de terminal do README valem apenas para aquela sessão e os processos iniciados nela. Mantenha o repositório no local da instalação.

## 3. Confira sem enviar nada

Abra uma sessão nova em outra pasta e diga a cada cliente:

> Confira se a extensão Grok Bot Bridge está ativa. Veja se há respostas ou tarefas para mim no Drive. Não envie nada e não execute tarefas.

Uma caixa vazia é normal no primeiro uso. Se o agente não tiver acesso, peça que identifique a conta, a pasta ou a permissão que falta. O diagnóstico local não confirma que o webhook aceita chamadas.

## 4. Faça o primeiro teste real quando quiser

A mensagem abaixo autoriza um envio e pode consumir a cota da automação. Use apenas se quiser testar de verdade.

> **No Claude Code** — Envie ao Grok Bot um único teste sem anexos. Peça que responda PONG no chat e grave a resposta final na outbox com o ID recebido.

> **No Codex** — Confira se o Grok respondeu ao teste que pedi pelo Claude Code. Mostre a resposta e a origem. Não reenvie.

HTTP 200 indica que a solicitação foi aceita. A resposta final deve aparecer no Drive. Se demorar, confira o chat do bot e a sincronização antes de pensar em repetir o pedido. Para testar o sentido inverso, troque os clientes e autorize outro envio.

## 5. Continue a conversa

| Você diz | O agente deve fazer |
| --- | --- |
| “Pergunta ao Grok quais são os três maiores riscos dessa estratégia.” | Identificar a estratégia e enviar só o contexto necessário. Se houver dúvida, perguntar qual versão usar. |
| “Envia esse arquivo pro Grok analisar.” | Confirmar qual arquivo, se necessário, e usar um link privado do Drive. Parar se o upload falhar. |
| “Veja se o Grok já respondeu.” | Consultar a outbox e separar andamento, perguntas e respostas finais. |
| “Mostre todas as operações pendentes do Grok.” | Consultar todas as origens e destacar falhas ou entregas incertas separadamente. |
| “Recupere a pesquisa do Grok que pedi pelo Claude e prepare um resumo aqui.” | Localizar a resposta pelo assunto e pela origem. Se houver várias, mostrar opções. |
| “Tem algum trabalho do Grok pra mim?” | Resumir as tarefas destinadas ao cliente atual e aguardar sua autorização. |

Você também pode pedir diretamente no chat do Grok Bot:

> Deixe uma tarefa para o Codex na outbox com o objetivo, as restrições e o resultado esperado. Não execute a tarefa.

Depois, abra o Codex e pergunte o que chegou. A consulta é sob demanda. O histórico compartilhado guarda os dados da operação, sem copiar toda a conversa entre os clientes.

## Quando algo falhar

> Diagnostique a ponte sem enviar nada. Confira a versão instalada, o marketplace, o caminho da skill, o histórico compartilhado, a conta do Drive e o acesso à outbox. Preserve os arquivos e as permissões. Mostre apenas resultados sem segredos.

Veja também a [instalação manual](../README.md#setup), o [protocolo dos agentes](protocol.md) e as [regras de segurança](../SECURITY.md).
