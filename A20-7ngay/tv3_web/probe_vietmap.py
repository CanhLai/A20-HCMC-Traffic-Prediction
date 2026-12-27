
"""Thử VIETMAP Route API."""

from tv3_web.vietmap_client import get_route, VietmapError


def main():
    print("Dang ket noi VIETMAP...", flush=True)

    origin = (10.79628438955497, 106.70592293472612)
    destination = (10.801891047584164, 106.70660958023404)

    try:
        data = get_route(
            origin,
            destination,
            vehicle="motorcycle",
        )

        path = data["paths"][0]
        points = path.get("points", {})
        coordinates = (
            points.get("coordinates", [])
            if isinstance(points, dict)
            else []
        )

        print("VIETMAP API: SUCCESS")
        print("Distance:", path.get("distance"), "m")
        print("Travel time:", path.get("time"), "ms")
        print("Geometry type:", points.get("type"))
        print("Coordinate count:", len(coordinates))

        if coordinates:
            print("First coordinate:", coordinates[0])
            print("Last coordinate:", coordinates[-1])

    except (VietmapError, KeyError, TypeError, ValueError) as exc:
        print("VIETMAP API: FAILED")
        print("Reason:", exc)


if __name__ == "__main__":
    main()
