# %%
import math
import random
from typing import Any, Callable, Optional, Tuple

RAIO_PADRAO_M = 500
LAT_MIN, LAT_MAX = -24.10, -23.30
LON_MIN, LON_MAX = -46.90, -46.30


class ErroDeEntrada(ValueError):
    """Coordenadas ou parâmetros inválidos."""


def distancia_haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calcula a distância em metros entre dois pontos."""
    raio_terra_m = 6_371_000.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)
    a = (
        math.sin(d_phi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2)
        * math.sin(d_lambda / 2) ** 2
    )
    a = max(0.0, min(1.0, a))
    return raio_terra_m * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def converter_numero(valor: Any, rotulo: str) -> float:
    """Converte números ou textos separados por ponto ou vírgula."""
    if isinstance(valor, bool):
        raise ErroDeEntrada(f"{rotulo}: valor booleano não é uma coordenada válida.")
    if isinstance(valor, (int, float)):
        return float(valor)
    if not isinstance(valor, str):
        raise ErroDeEntrada(f"{rotulo}: tipo inválido ({type(valor).__name__}).")
    limpo = valor.strip().replace("−", "-").replace(",", ".")
    if not limpo:
        raise ErroDeEntrada(f"{rotulo}: valor vazio.")
    try:
        return float(limpo)
    except ValueError:
        raise ErroDeEntrada(f"{rotulo}: '{valor}' não é um número válido.") from None


def validar_coordenada(lat: Any, lon: Any, nome: str = "Ponto") -> Tuple[float, float]:
    """Valida latitude, longitude e região atendida pela SPTrans."""
    lat = converter_numero(lat, f"{nome}: latitude")
    lon = converter_numero(lon, f"{nome}: longitude")
    if not math.isfinite(lat) or not math.isfinite(lon):
        raise ErroDeEntrada(f"{nome}: latitude e longitude não podem ser NaN ou infinitas.")
    if not -90 <= lat <= 90:
        raise ErroDeEntrada(f"{nome}: latitude fora do intervalo [-90, 90]: {lat}.")
    if not -180 <= lon <= 180:
        raise ErroDeEntrada(f"{nome}: longitude fora do intervalo [-180, 180]: {lon}.")
    if not (LAT_MIN <= lat <= LAT_MAX and LON_MIN <= lon <= LON_MAX):
        raise ErroDeEntrada(f"{nome}: ({lat}, {lon}) está fora da região atendida pela SPTrans.")
    return lat, lon


def validar_raio(raio_m: Any) -> float:
    """Valida o raio de proximidade."""
    raio = converter_numero(raio_m, "Raio")
    if not math.isfinite(raio) or not 1 <= raio <= 1000:
        raise ErroDeEntrada(f"O raio deve estar entre 1 e 1000 metros (recebido: {raio_m}).")
    return raio


def validar_par(origem: Any, destino: Any, raio_m: Any = RAIO_PADRAO_M):
    """Valida origem, destino e raio em conjunto."""
    try:
        if (isinstance(origem, (str, bytes)) or isinstance(destino, (str, bytes))
                or len(origem) != 2 or len(destino) != 2):
            raise ErroDeEntrada("Origem e destino devem ser pares (latitude, longitude).")
        origem = validar_coordenada(origem[0], origem[1], "Origem")
        destino = validar_coordenada(destino[0], destino[1], "Destino")
    except ErroDeEntrada:
        raise
    except (TypeError, IndexError, KeyError):
        raise ErroDeEntrada("Origem e destino devem ser pares (latitude, longitude).") from None
    raio_m = validar_raio(raio_m)
    distancia = distancia_haversine(*origem, *destino)
    if distancia <= raio_m:
        raise ErroDeEntrada("Origem e destino estão a uma distância menor ou igual ao raio.")
    return origem, destino, raio_m


PARES_EXEMPLO = {
    "paulista_pinheiros": ((-23.5614, -46.6559), (-23.5671, -46.6919), "MASP -> Largo da Batata"),
    "se_lapa": ((-23.5503, -46.6339), (-23.5214, -46.7036), "Praça da Sé -> Terminal Lapa"),
    "santana_se": ((-23.4989, -46.6252), (-23.5503, -46.6339), "Terminal Santana -> Praça da Sé")
}
REGIAO_SORTEIO = (-23.65, -23.46, -46.78, -46.50)


def gerar_coordenadas(modo: str = "exemplo", exemplo: str = "paulista_pinheiros",
                      semente: Optional[int] = None, dist_min_m: float = 2500,
                      dist_max_m: float = 10000, max_tentativas: int = 1000):
    """Gera coordenadas fixas ou aleatórias."""
    if modo == "exemplo":
        if exemplo not in PARES_EXEMPLO:
            raise ErroDeEntrada(f"Exemplo desconhecido: {exemplo}. Opções: {list(PARES_EXEMPLO)}")
        return PARES_EXEMPLO[exemplo]
    if modo == "aleatorio":
        rng = random.Random(semente)
        lat_min, lat_max, lon_min, lon_max = REGIAO_SORTEIO
        for _ in range(max_tentativas):
            origem = (round(rng.uniform(lat_min, lat_max), 5), round(rng.uniform(lon_min, lon_max), 5))
            destino = (round(rng.uniform(lat_min, lat_max), 5), round(rng.uniform(lon_min, lon_max), 5))
            distancia = distancia_haversine(*origem, *destino)
            if dist_min_m <= distancia <= dist_max_m:
                return origem, destino, f"Par aleatório (semente={semente})"
        raise ErroDeEntrada("Não foi possível sortear um par dentro da distância pedida.")
    raise ErroDeEntrada("Modo desconhecido: {modo}. Use 'exemplo' ou 'aleatorio'.".format(modo=modo))


def pedir_ponto(nome: str, input_fn: Callable[[str], str] = input,
                max_tentativas: int = 3) -> Tuple[float, float]:
    """Pede e valida latitude e longitude."""
    for tentativa in range(1, max_tentativas + 1):
        try:
            latitude = input_fn(f"{nome} - latitude (ex.: -23.5614): ")
            longitude = input_fn(f"{nome} - longitude (ex.: -46.6559): ")
            return validar_coordenada(latitude, longitude, nome)
        except ErroDeEntrada as exc:
            print(f"Entrada inválida: {exc} (tentativa {tentativa}/{max_tentativas})")
    raise ErroDeEntrada(f"{nome}: número máximo de tentativas excedido.")


def pedir_raio(input_fn: Callable[[str], str] = input, max_tentativas: int = 3) -> float:
    """Pede e valida o raio de proximidade."""
    for tentativa in range(1, max_tentativas + 1):
        try:
            texto = input_fn("Raio em metros, de 1 a 1000 " f"[{RAIO_PADRAO_M}]: ")
            if not isinstance(texto, str):
                raise ErroDeEntrada("O raio deve ser informado como texto.")
            texto = texto.strip()
            if texto:
                return validar_raio(texto)
            return RAIO_PADRAO_M
        except ErroDeEntrada as exc:
            print(f"Entrada inválida: {exc} (tentativa {tentativa}/{max_tentativas})")
    raise ErroDeEntrada("Raio: número máximo de tentativas excedido.")


def receber_coordenadas_do_usuario(input_fn: Callable[[str], str] = input):
    """Recebe origem, destino e raio."""
    origem = pedir_ponto("Origem", input_fn)
    destino = pedir_ponto("Destino", input_fn)
    raio = pedir_raio(input_fn)
    return validar_par(origem, destino, raio)


def executar_requisito_1(input_fn: Callable[[str], str] = input):
    """Executa o requisito 1."""
    print("\n=== Requisito 1 - Entrada de coordenadas ===")
    print("1. Digitar coordenadas")
    print("2. Usar um exemplo")
    print("3. Gerar coordenadas aleatórias")
    try:
        opcao = input_fn("Escolha uma opção [1]: ").strip() or "1"
        if opcao == "1":
            origem, destino, raio = receber_coordenadas_do_usuario(input_fn)
            descricao = "Coordenadas informadas pelo usuário"
        elif opcao == "2":
            print("\nExemplos disponíveis:")
            for chave, dados in PARES_EXEMPLO.items():
                print(f"- {chave}: {dados[2]}")
            chave = input_fn("Nome do exemplo [paulista_pinheiros]: ").strip()
            if not chave:
                chave = "paulista_pinheiros"
            origem, destino, descricao = gerar_coordenadas("exemplo", chave)
            raio = pedir_raio(input_fn)
            origem, destino, raio = validar_par(origem, destino, raio)
        elif opcao == "3":
            texto_semente = input_fn("Semente opcional (Enter para sortear): ").strip()
            if texto_semente:
                try:
                    semente = int(texto_semente)
                except ValueError:
                    raise ErroDeEntrada("A semente deve ser um número inteiro.") from None
            else:
                semente = None
            origem, destino, descricao = gerar_coordenadas("aleatorio", semente=semente)
            raio = pedir_raio(input_fn)
            origem, destino, raio = validar_par(origem, destino, raio)
        else:
            raise ErroDeEntrada("Opção inválida. Escolha 1, 2 ou 3.")
    except ErroDeEntrada as exc:
        print(f"Erro: {exc}")
        raise
    distancia = distancia_haversine(*origem, *destino)
    print("\nDados validados:")
    print(f"- Origem: latitude {origem[0]}, longitude {origem[1]}")
    print(f"- Destino: latitude {destino[0]}, longitude {destino[1]}")
    print(f"- Raio: {raio:.0f} metros")
    print(f"- Distância: {distancia:.1f} metros")
    print(f"- Fonte: {descricao}")
    return origem, destino, raio


if __name__ == "__main__":
    try:
        executar_requisito_1()
    except ErroDeEntrada:
        pass



