# Estendendo o NightHawk — Adicionando Ferramentas

O registro de ferramentas é declarativo. Para adicionar uma nova
ferramenta Kali, abra `nighthawk/tools/registry.py` e acrescente:

```python
r.add(Tool(
    name="arjun",
    binary="arjun",
    phase="web",
    description="Parameter discovery for HTTP endpoints.",
    templates=[
        "arjun -u {url} -oJ /tmp/arjun.json",
    ],
    min_aggressiveness=2,
    destructive=False,
    tags=("params", "web"),
))
```

## Placeholders suportados nos templates

| Slot | Descrição |
|---|---|
| `{domain}` | Domínio seed (ex: `acme.example`) |
| `{host}` | Host conhecido da memória (FQDN ou IP) |
| `{url}` | URL conhecida da memória (ex: `https://a.acme.example`) |
| `{listfile}` | Nome de arquivo com lista de hosts/urls gerado pelo agente |
| `{term}` | Termo livre (para `searchsploit`, etc.) |

Se algum slot não existir no contexto atual, o template é pulado.

## Adicionando um parser

Crie `nighthawk/parsers/arjun.py`:

```python
import json
from dataclasses import dataclass

@dataclass
class ArjunResult:
    url: str
    params: list[str]

def parse_arjun(output: str) -> list[ArjunResult]:
    try:
        obj = json.loads(output)
    except Exception:
        return []
    return [ArjunResult(url=k, params=v) for k, v in obj.items()]
```

Exporte em `nighthawk/parsers/__init__.py` e chame em
`agent.analyze` quando o comando contiver `"arjun"`.

## Adicionando uma classe de vulnerabilidade

`nighthawk/knowledge/vulns.py`:

```python
_add(VulnClass(
    key="prototype_pollution",
    title_en="Prototype Pollution",
    cwe="CWE-1321",
    default_severity="high",
    default_cvss=8.1,
    description_en="...",
    remediation_en="...",
    tags=("client", "owasp-a03"),
))
```

O agente usará automaticamente esta entrada para enriquecer achados
categorizados como `prototype_pollution`.

## Boas práticas

- **Nunca** deixe ferramentas interativas no template. Sempre passe
  `-silent`, `-q`, `--batch`, `--no-update`, etc.
- Prefira saídas estruturadas: `-json`, `-jsonl`, `-oJ`, `-oX`.
- Marque ferramentas realmente destrutivas com `destructive=True` e
  adicione o binário à soft blocklist em `config/default.yaml`.
- Teste o parser com um fixture de saída real antes de subir.
