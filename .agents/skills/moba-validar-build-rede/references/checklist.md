# Checklist de validação em rede

Base de origem: `PLANO.md` (estado da validação e roteiro de aceite) e `README.md` na `main`.

| Item | Compilado | Executado | Evidência necessária |
|---|---|---|---|
| Cliente Windows | ☐ | ☐ | Commit, versão do sistema, posições finais |
| Servidor Linux no Docker | ☐ | ☐ | Mensagem de início do servidor, versão do Docker |
| Movimento simultâneo | n/a | ☐ | Posições iguais nos dois clientes e no servidor |
| Destino inválido (fora da arena, obstáculo, NaN, infinito) | n/a | ☐ | `MovementTests.RejectedInputDoesNotChangeAnOngoingMovement` e `AuthoritativeMovementTests` passam; posição e destino iguais |
| Parada | n/a | ☐ | Linhas `[NntMoba] Repouso` dos clientes iguais às do servidor |
| Reconexão (separada da parada) | n/a | ☐ | Sem duplicata; o outro cliente continua |
| Outros clientes ou plataformas | ☐ | ☐ | Evidência própria; senão, "não coberto" |

Exemplo histórico: a validação Windows com servidor Linux registrada em `PLANO.md`, com PRs 11, 12 e 14 como fonte. Serve de modelo de relatório, não de prova para um commit novo.
