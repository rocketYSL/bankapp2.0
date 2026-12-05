from wsgiref.simple_server import make_server

from http1 import HTTPRequest
from router import Router
from controller import AuthController, UserController, PageController

router = Router()
router.register(AuthController)
router.register(UserController)


def application(environ, start_response):
    """ WSGI-приложение: находит обработчик маршрута и отправляет ответ """
    request = HTTPRequest(environ)
    response = router.dispatch(request)
    if response is None:
        response = PageController(request).show()

    return response.send(start_response)


if __name__ == '__main__':
    with make_server('', 5500, application) as httpd:
        print('Сервер запущен на порту 5500...')
        httpd.serve_forever()