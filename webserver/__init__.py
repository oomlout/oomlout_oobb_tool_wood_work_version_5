def create_app(*args, **kwargs):
    # Importing taxonomy helpers for a CAD build must not start the web app.
    from webserver.app import create_app as factory
    return factory(*args, **kwargs)

__all__ = ["create_app"]
