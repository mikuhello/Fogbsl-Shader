"""GPU timings in milliseconds, shared by single-pass and interleaved tests."""


def draw_ms(ctx, vao, draws):
    query = ctx.query(time=True)
    with query:
        for _ in range(draws):
            vao.render(vertices=3)
    return query.elapsed / (draws * 1e6)
