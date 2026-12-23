# Como instalar e usar o Grok Bot Bridge por conversa

Abra o Codex ou o Claude Code em qualquer projeto. Você pode começar mesmo sem a extensão instalada. Para o fluxo completo, você precisa de um Grok Bot configurado como [Cursor Automation](https://cursor.com/automations) com webhook e acesso ao Google Drive.

## 1. Cole esta mensagem no agente

```text
Instale e configure o https://github.com/lucioamor/grokbot-bridge
para o meu usuário nos clientes disponíveis, Codex e Claude Code.

Leia o README e o SECURITY.md. Procure uma instalação anterior e confira
a origem. Se precisar clonar, use uma pasta permanente fora do projeto
atual. Preserve minhas alterações. Verifique Python 3.11+, as CLIs e os
marketplaces. Se já estiver instalado, confira a versão antes de atualizar.

No Windows com os dois clientes, use PowerShell 7 e scripts/install.ps1.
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
| Cursor Automation | Habilite o webhook, permita que o bot leia anexos e grave respostas e incorpore o [bloco de instruções](automation-instruction.md) às regras existentes. Salve a automação. |
| Credenciais | Configure `GROKBOT_WEBHOOK_URL` e `GROKBOT_WEBHOOK_KEY` em privado. Use só o token, sem o prefixo Bearer. Veja os [comandos com entrada oculta](../README.md#credentials). |
| Codex e Claude Code | Conecte a conta correta do Drive em cada cliente. Para receber por uma pasta sincronizada, peça ao agente que configure o [drive.json privado](../README.md#how-replies-work). Para enviar anexos, o conector precisa conseguir fazer upload e devolver um link privado. |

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
| “Mostre todas as operações pendentes do Grok.” | Consultar as duas origens e destacar falhas ou entregas incertas separadamente. |
| “Recupere a pesquisa do Grok que pedi pelo Claude e prepare um resumo aqui.” | Localizar a resposta pelo assunto e pela origem. Se houver várias, mostrar opções. |
| “Tem algum trabalho do Grok pra mim?” | Resumir as tarefas destinadas ao cliente atual e aguardar sua autorização. |

Você também pode pedir diretamente no chat do Grok Bot:

> Deixe uma tarefa para o Codex na outbox com o objetivo, as restrições e o resultado esperado. Não execute a tarefa.

Depois, abra o Codex e pergunte o que chegou. A consulta é sob demanda. O histórico compartilhado guarda os dados da operação, sem copiar toda a conversa entre os clientes.

## Quando algo falhar

> Diagnostique a ponte sem enviar nada. Confira a versão instalada, o marketplace, o caminho da skill, o histórico compartilhado, a conta do Drive e o acesso à outbox. Preserve os arquivos e as permissões. Mostre apenas resultados sem segredos.

Veja também a [instalação manual](../README.md#setup), o [protocolo dos agentes](protocol.md) e as [regras de segurança](../SECURITY.md).
