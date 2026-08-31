"""Business-logic layer.

Route handlers stay thin: they parse/authorize, call a service, and shape the
response. Services own the rules and talk to the repositories - which keeps the
rules unit-testable without spinning up HTTP.
"""
