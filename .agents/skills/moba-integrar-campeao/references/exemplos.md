# Exemplo: Tigre na Brasa

Origem: `codex/tigre-na-brasa` em `64d471c` (modelo e animação, fora da `main`) e `main` em `b71e400`. Nada abaixo é pré-requisito.

## Do briefing ao treino

1. Ficha → simulação (PR 21: Lombra e clínche) → treino com três dummies, HUD e F3–F6 (PR 22) → controles (PRs 23–24: A-Move, botão direito, cancelamento, conjuração por slot).
2. Defeitos achados e corrigidos antes de avançar: perda fracionária no limiar da Lombra; lentidão perdida em sobreposição de efeitos; disparo ao cancelar perto do fim da recarga; arraste que não retomava ao sair da parede.
3. Ativo: GLB → FBX, mapas e prefab no Unity. Primeira integração com 11 clipes; passe anatômico, 13; v1, 15.
4. Revisão em jogo: impactos precoces, pouco pivô e andar caricato levaram ao protocolo de revisão de movimento; a passada foi prototipada e mostrada antes de integrar.
5. Testes de reprodução cobrem apoio, mãos, abertura da guarda, retomada após parada a 30 e 60 Hz, Teep entre os socos e a saída do R+W.

## Nascimento (`d1a8cf3`)

Reutiliza o processo de arte e integração com duas formas e kit próprio, sem Lombra.

## Lacunas conhecidas

Sem prova de combate em rede, sem aceite mobile recente, sem CI com licença do Unity. Não as declare como feitas.
