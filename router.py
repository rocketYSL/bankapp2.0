def route(path, methods=('GET',)):
    """Декоратор для методов контроллера: только помечает метод маршрутом"""
    def decorator(func):
            func._route = (path,tuple(methods))
            return func        
    return decorator

class Router:
    """Хранит таблицу маршрутов и находит обработчик для запроса."""

    def __init__(self):
        self.routes = []    # список записей (метод, путь, обработчик)

    def add(self, method, path, handler):
        """Регистрирует обработчик для пары (метод, путь)."""
        self.routes.append((method, path, handler))

    def register(self, controller_class):
        """Просматривает класс и регистрирует все методы, помеченные @route."""
        for name in dir(controller_class):
            method = getattr(controller_class, name)
            route_info = getattr(method, '_route', None)
            if route_info is None:
                continue                        # обычный метод, маршрута нет
            path, http_methods = route_info
            handler = self._make_handler(controller_class, name)
            for http_method in http_methods:
                self.add(http_method, path, handler)

    @staticmethod
    def _make_handler(controller_class, method_name):
        """Создаёт функцию-обработчик: на каждый запрос новый объект контроллера"""
        def handler(request):
            controller = controller_class(request)
            return getattr(controller, method_name)()
        return handler

    def dispatch(self, request):
        """Ищет обработчик и вызывает его. Если маршрута нет, возвращает None."""
        for method, path, handler in self.routes:
            if request.method == method and request.path == path:
                return handler(request)
        return None