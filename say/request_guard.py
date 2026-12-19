"""HTTP boundaries shared by the loopback editor and reader intake."""
import ipaddress
import re


PROXIES = {"127.0.0.1", "::1"}
# Keep local filesystem references and private account or review identifiers
# out of material that can be promoted to a public page.
PRIVATE_DETAIL = re.compile(
    r"(?:file://|[a-z]:\\|(?<!\w)(?:~/(?!/)|/(?:home|users|tmp|root|var|mnt)/)"
    r"|\b(?:[ucsx][0-9a-f]{6,32}|[0-9a-f]{24}|[0-9a-f]{32})\b)", re.I)


def address(value):
    if "%" in value:  # no scoped addresses in HTTP forwarding headers
        raise ValueError
    ip = ipaddress.ip_address(value)
    return getattr(ip, "ipv4_mapped", None) or ip


def client(request):
    """One visitor key. Trust only the local site proxy and the local HTTPS edge."""
    try:
        peer = address(request.client_address[0])
    except ValueError:
        return "unknown"
    ip = peer
    if str(peer) in PROXIES:
        fields = request.headers.get_all("X-Forwarded-For", [])
        if len(fields) == 1:
            # Caddy normally sends one address. During a rolling upgrade the
            # old chain may also contain the HTTPS edge's loopback address.
            hops = fields[0].rsplit(",", 2)
            try:
                ip = address(hops[-1].strip())
                if str(ip) in PROXIES and len(hops) > 1:
                    ip = address(hops[-2].strip())
            except ValueError:
                ip = peer
    if ip.version == 6 and not ip.is_loopback:
        ip = ipaddress.ip_network((ip, 64), strict=False).network_address
    return str(ip)


def same_origin(headers, *, local=False):
    hosts = headers.get_all("Host", [])
    if len(hosts) != 1 or headers.get_all("Sec-Fetch-Site", ["same-origin"]) != ["same-origin"]:
        return False
    scheme = "http://" if local else "https://"
    return headers.get_all("Origin", []) == [scheme + hosts[0]]


def framed(headers, maximum):
    values = headers.get_all("Content-Length", [])
    return ("Transfer-Encoding" not in headers and len(values) == 1
            and len(headers.get_all("Content-Type", [])) <= 1
            and bool(re.fullmatch(r"[0-9]{1,8}", values[0])) and int(values[0]) <= maximum)
