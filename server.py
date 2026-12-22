import os
import urllib.parse
import httpx
import uvicorn
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("vworld-map-mcp", host="0.0.0.0", stateless_http=True)

API_KEY = os.environ.get("VWORLD_API_KEY", "")
DOMAIN = os.environ.get("VWORLD_DOMAIN", "https://marketbz.com/companyDetail/4111475386")


@mcp.tool()
async def get_coordinates(address: str, addr_type: str = "parcel") -> dict:
    """
    지번(parcel) 또는 도로명(road) 주소를 입력받아 위도(lat), 경도(lon) 좌표를 반환합니다.
    """
    url = "https://api.vworld.kr/req/address"
    params = {
        "service": "address",
        "request": "getcoord",
        "version": "2.0",
        "crs": "epsg:4326",
        "address": address,
        "refine": "true",
        "simple": "false",
        "format": "json",
        "type": addr_type,
        "key": API_KEY,
        "domain": DOMAIN,
    }
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.get(url, params=params)
        data = resp.json()

    status = data.get("response", {}).get("status")
    if status != "OK" and addr_type == "parcel":
        params["type"] = "road"
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(url, params=params)
            data = resp.json()

    return data


@mcp.tool()
async def get_satellite_map_url(
    lon: float,
    lat: float,
    zoom: int = 17,
    basemap: str = "PHOTO_HYBRID",
    include_cadastral: bool = True,
    width: int = 800,
    height: int = 600,
) -> dict:
    """
    경도(lon)와 위도(lat)를 기준으로 브이월드 위성사진 이미지 URL을 생성합니다.
    basemap 옵션: PHOTO(순수 위성), PHOTO_HYBRID(위성+지명/도로명), GRAPHIC(일반지도)
    include_cadastral: True이면 연속지적도(지번 경계선)를 함께 표시합니다.
    """
    params = {
        "service": "image",
        "request": "getmap",
        "format": "png",
        "basemap": basemap,
        "center": f"{lon},{lat}",
        "crs": "epsg:4326",
        "zoom": str(zoom),
        "size": f"{width},{height}",
        "marker": f"point:{lon} {lat}|label:대상지",
        "key": API_KEY,
        "domain": DOMAIN,
    }
    if include_cadastral:
        params["layers"] = "lp_pa_cbnd_bubun"

    query_str = urllib.parse.urlencode(params)
    image_url = f"https://api.vworld.kr/req/image?{query_str}"
    return {
        "image_url": image_url,
        "center": {"lon": lon, "lat": lat},
        "zoom": zoom,
        "basemap": basemap,
        "cadastral_included": include_cadastral,
    }


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8000"))
    app = mcp.streamable_http_app()
    uvicorn.run(app, host="0.0.0.0", port=port)
