"""Apply Dieter's local-only WebViewer policy to the pinned Studio server."""

from importlib.metadata import distribution


def main():
    studio = distribution("mujoco-studio")
    if studio.version != "4.1.0":
        raise RuntimeError(f"Review the Studio server adjustments for {studio.version}")
    path = studio.locate_file("mujoco/studio/web/web_server.py")
    source = path.read_text()
    edits = [
        # In 4.1.0 both response hooks add these headers. websockets.Headers
        # appends duplicate values, which Chrome rejects for COOP and COEP.
        (
            '      response.headers["Cross-Origin-Opener-Policy"] = "same-origin"\n'
            '      response.headers["Cross-Origin-Embedder-Policy"] = "require-corp"\n'
            '      response.headers["Access-Control-Allow-Origin"] = "*"\n',
            '      for name, value in (\n'
            '          ("Cross-Origin-Opener-Policy", "same-origin"),\n'
            '          ("Cross-Origin-Embedder-Policy", "require-corp"),\n'
            '          ("Access-Control-Allow-Origin", "*"),\n'
            '      ):\n'
            '        if name not in response.headers:\n'
            '          response.headers[name] = value\n',
        ),
        # This deployment serves a fixed model, so reject uploads before
        # opening a WebSocket or allocating any upload buffers.
        (
            '      if path in ("/ui", "/state", "/drop"):\n',
            '      if path == "/drop":\n'
            '        return Response(403, "Forbidden", Headers(), b"Model uploads disabled\\n")\n'
            '      if path in ("/ui", "/state"):\n',
        ),
    ]
    for before, after in edits:
        if after in source:
            continue
        if source.count(before) != 1:
            raise RuntimeError("The pinned Studio server no longer matches the expected source")
        source = source.replace(before, after)
    path.write_text(source)


if __name__ == "__main__":
    main()
