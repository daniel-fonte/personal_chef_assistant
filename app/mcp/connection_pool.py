import httpx2

# Um único pool HTTP para toda a aplicação
_POOL = httpx2.AsyncHTTPTransport()


class SharedPool(httpx2.AsyncBaseTransport):
    """Compartilha o transporte sem permitir que os clientes o fechem."""

    handle_async_request = _POOL.handle_async_request

    async def aclose(self) -> None:
        pass


def client_factory(**kwargs) -> httpx2.AsyncClient:
    return httpx2.AsyncClient(
        transport=SharedPool(),
        **kwargs
    )


async def close_connection_pool() -> None:
    """Fecha o pool quando a aplicação for encerrada."""
    await _POOL.aclose()