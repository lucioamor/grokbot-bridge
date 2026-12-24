# GrokBot Dock conversation guide

[English](#english) · [Português](#português)

## English

Use any supported client. Bring a [Grok Bot routine with a webhook trigger](https://docs.grok.com/grok-bot/routine-triggers) and private Drive access.

One skill serves all clients. For Hermes or OpenClaw, specify the intended profile. On a shared machine ask “Show the target skill directory and who can use it before installing.” See [custom client setup](../README.md#add-a-client).

### 1. Ask your agent to install GrokBot Dock

```text
Install https://github.com/lucioamor/grokbot-dock for my local clients.
Follow README.md and SECURITY.md. Verify the checkout or clone outside
this project. Preserve local changes. Check Drive access and credentials
privately. Never request or reveal secrets in chat, call the webhook, upload files
or change sharing. Run offline tests. Verify skills from another folder.
Report results and blockers.
```

### 2. Connect your accounts once

| Where | What to do |
| --- | --- |
| Google Drive | Create or reuse a private `!Grok Bot` folder with two direct subfolders, `uploads` and `outbox`. |
| Grok Bot routine | Enable the webhook, give the bot access to read uploads and write replies, merge the [instruction block](automation-instruction.md) into the existing rules and save. |
| Credentials | Run `grokbot-dock setup` in your own terminal, or set `GROKBOT_WEBHOOK_URL` and `GROKBOT_WEBHOOK_KEY` privately using the [masked prompts](../README.md#credentials). Enter the token without the Bearer prefix. |
| Each client | Connect the correct Drive account or ask your agent to configure [local sync](../README.md#how-replies-work) for reading. Attachments require a connector that can upload and return a private link. |

Windows user variables persist across sessions. The terminal examples in the README apply only to that session and processes started from it. Keep the checkout in place.

### 3. Check the setup without sending anything

Start a new session in a different folder and ask each client the same question.

> Is GrokBot Dock enabled? Check Drive for replies and tasks for me. Do not send anything or execute tasks.

An empty inbox is normal on first use. If access fails, ask which account, folder or permission is missing. Offline checks cannot confirm webhook delivery.

### 4. Try one live handoff

The first message authorizes a live run and may consume quota.

> **In Claude Code** — Send Grok Bot one test without attachments. Ask it to reply PONG in chat and save the final reply in the outbox using the request ID.

> **In Codex** — Check Grok’s reply to my Claude Code test. Show the answer and which client sent the request. Do not resend.

HTTP 200 confirms acceptance. Check Drive for the final reply. If delayed, check chat and sync before any retry. Reversing roles requires a new authorization.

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

Then ask Codex what arrived. Checks happen on demand. GrokBot Dock shares operation metadata and replies without copying private chat transcripts.

### Troubleshoot by chat

> Diagnose GrokBot Dock without sending anything. Check the installed version, marketplace, skill path, shared history, Drive account and outbox access. Preserve files and permissions. Keep credentials private.

[Manual setup](../README.md#setup) · [Agent protocol](protocol.md) · [Security](../SECURITY.md)

---

## Português

**Como instalar e usar o GrokBot Dock por conversa**

Use qualquer cliente compatível. Tenha uma [rotina do Grok Bot com gatilho de webhook](https://docs.grok.com/grok-bot/routine-triggers) e acesso privado ao Drive.

Todos usam a mesma skill. Para Hermes ou OpenClaw, indique o perfil. Em máquina compartilhada, peça “Mostre a pasta de destino e quem terá acesso antes de instalar.” Veja [como adicionar outro cliente](../README.md#add-a-client).

## Instalação rápida pelo npm

Requer Node.js 20+, Python 3.11+ e uma rotina do Grok Bot com webhook.

```sh
npm install -g grokbot-dock
grokbot-dock setup
grokbot-dock setup --drive "/caminho/absoluto/!Grok Bot"
grokbot-dock doctor
```

Rode o `setup` você mesmo no terminal: a URL e a chave são digitadas sem aparecer na tela e vão para o cofre do sistema. O passo com `--drive` só vale para pasta do Drive sincronizada. Depois, incorpore o [bloco de instruções](automation-instruction.md) à rotina.

```sh
npx grokbot-dock ask --dry-run -- "Prévia sem envio"
npx grokbot-dock ask "Liste os três maiores riscos deste plano: ..."
```

O comando `ask` envia uma vez e aguarda até 600 segundos na pasta sincronizada. Use `--json` para automação ou `--async` para receber o ID sem aguardar. Se o prazo acabar, retome com `grokbot-dock wait <ID>` e `grokbot-dock read <ID>`. Repetir a pergunta gera um novo envio. Sem origem explícita, o Dock usa a instalação, o arquivo opcional `source.json` ao lado do histórico ou `cli`.

`wait` termina com 0 (resposta final), 2 (ainda pendente), 3 (o bot fez uma pergunta) ou 4 (conflito ou erro). Para continuar um pedido, use `reply <ID> "texto"`, que faz um novo envio. `list`, `last` e `watch` mostram a caixa de entrada sem enviar nada, e `init` guia a configuração. Se preferir instalar conversando com o agente, siga os passos abaixo.

## 1. Cole esta mensagem no agente

```text
Instale https://github.com/lucioamor/grokbot-dock nos meus clientes locais.
Siga README.md e SECURITY.md. Verifique o repositório ou clone fora deste
projeto. Preserve alterações locais. Confira o Drive e as credenciais em
privado. Não peça nem revele segredos no chat, acione o webhook, envie arquivos ou
altere permissões. Rode os testes offline. Verifique as skills em outra
pasta. Relate resultados e bloqueios.
```

## 2. Conecte o bot uma vez

| Onde | O que conferir |
| --- | --- |
| Google Drive | Na conta escolhida, crie ou reutilize a pasta privada `!Grok Bot` com as subpastas `uploads` e `outbox`. |
| Rotina do Grok Bot | Habilite o webhook, permita que o bot leia anexos e grave respostas e incorpore o [bloco de instruções](automation-instruction.md) às regras existentes. Salve a automação. |
| Credenciais | Rode `grokbot-dock setup` no seu terminal, ou configure `GROKBOT_WEBHOOK_URL` e `GROKBOT_WEBHOOK_KEY` em privado. Use só o token, sem o prefixo Bearer. Veja os [comandos com entrada oculta](../README.md#credentials). |
| Cada cliente | Conecte a conta correta do Drive em cada cliente. Para receber por uma pasta sincronizada, peça ao agente que configure o [drive.json privado](../README.md#how-replies-work). Para enviar anexos, o conector precisa conseguir fazer upload e devolver um link privado. |

No Windows, as variáveis do usuário funcionam entre sessões. Os exemplos de terminal do README valem apenas para aquela sessão e os processos iniciados nela. Mantenha o repositório no local da instalação.

## 3. Confira sem enviar nada

Abra uma sessão nova em outra pasta e diga a cada cliente:

> Confira se a extensão GrokBot Dock está ativa. Veja se há respostas ou tarefas para mim no Drive. Não envie nada e não execute tarefas.

Uma caixa vazia é normal no primeiro uso. Se o agente não tiver acesso, peça que identifique a conta, a pasta ou a permissão que falta. O diagnóstico local não confirma que o webhook aceita chamadas.

## 4. Faça o primeiro teste real quando quiser

A primeira mensagem autoriza um envio real e pode consumir sua cota.

> **No Claude Code** — Envie ao Grok Bot um único teste sem anexos. Peça que responda PONG no chat e grave a resposta final na outbox com o ID recebido.

> **No Codex** — Confira se o Grok respondeu ao teste que pedi pelo Claude Code. Mostre a resposta e a origem. Não reenvie.

HTTP 200 confirma o recebimento. Busque a resposta final no Drive. Se demorar, confira chat e sincronização antes de reenviar. Inverter os papéis exige nova autorização.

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
