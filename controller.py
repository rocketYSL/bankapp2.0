import os
from html import escape

from database import UserRepository
from http1 import HTTPResponse
from module import StaticFileHandler
from router import route

users = UserRepository()      # хранилище пользователей: при запуске создаёт bank.db и таблицу users


def format_money(kopecks):
    """Переводит копейки (целое число) в строку с рублями: 15050 -> '150.50'."""
    return f'{kopecks // 100}.{kopecks % 100:02d}'


class BaseController:
    """Базовый класс контроллера: хранит объект запроса и общие методы."""
    def __init__(self, request):
        """request -- объект HTTPRequest с данными текущего запроса."""
        self.request = request

    def read_file(self, path):
        """ Чтение файла и возврат его содержимого """
        with open(path, 'r', encoding='utf-8') as f:
            return f.read()

    def html(self, body, status='200 OK'):
        """Возвращает HTML-ответ."""
        return HTTPResponse(body, status=status)

    def redirect(self, location):
        """Возвращает ответ, который перенаправляет браузер на другой адрес"""
        response = HTTPResponse(status='302 Found')
        response.add_header('Location', location)
        return response

    def message(self, title, text, link='/main', link_text='На главную', status='200 OK'):
        """Показывает страницу с коротким сообщением (шаблон templates/message.html)."""
        body = self.read_file('templates/message.html')
        values = {'title': title, 'text': text, 'link': link, 'link_text': link_text}
        for key, value in values.items():
            body = body.replace('{{' + key + '}}', escape(value))
        return self.html(body, status=status)


class AuthController(BaseController):
    """Контроллер для авторизации: вход в кабинет и выход из него."""
    @route('/login', methods=['POST'])
    def login(self):
        """Проверяет логин и пароль по базе, показывает кабинет или ошибку."""
        username = self.request.form_value('username').strip()
        password = self.request.form_value('password')

        if users.check_password(username, password):
            user = users.find_user(username)
            body = self.read_file('templates/account.html')
            body = body.replace('{{USER.username}}', escape(user['username']))
            body = body.replace('{{USER.balance}}', format_money(user['balance']))
            return self.html(body)

        return self.html(self.read_file('templates/loginerror.html'),
                         status='401 Unauthorized')

    @route('/logout', methods=('GET',))
    def logout(self):
        """Выход из кабинета: перенаправление на главную страницу."""
        return self.redirect('/')


class UserController(BaseController):
    """Контроллер пользователей: регистрация нового пользователя (POST /user)."""

    @route('/user', methods=['POST'])
    def create(self):
        """Принимает данные формы, проверяет их и сохраняет нового пользователя."""
        username = self.request.form_value('username').strip()
        password = self.request.form_value('password')

        error = self._validate(username, password)
        if error:
            return self.message('Ошибка регистрации', error,
                                link='/register', link_text='Назад',
                                status='400 Bad Request')

        if not users.add_user(username, password):
            return self.message('Ошибка регистрации', 'Такой логин уже занят.',
                                link='/register', link_text='Назад',
                                status='409 Conflict')

        return self.redirect('/main?registered=1')

    @staticmethod
    def _validate(username, password):
        """Проверяет логин и пароль. Возвращает текст ошибки или None, если всё верно."""
        if not 3 <= len(username) <= 30:
            return 'Логин должен содержать от 3 до 30 символов.'
        if len(password) < 6:
            return 'Пароль должен содержать не менее 6 символов.'
        return None


class PageController(BaseController):
    """Контроллер для статических страниц: главная, контакты, о нас (отдаёт файлы из папки static)"""
    static_finder = StaticFileHandler('static')

    def show(self):
        """Находит файл по адресу запроса или возвращает 404."""
        path = self.request.path
        if path == '/':
            path = '/main'
        if not os.path.splitext(path)[1]:
            path += '.html'

        content, detected_type = self.static_finder.getfile(path)

        if content is None:
            return self.html('<h1>404 Страница не найдена</h1>',
                             status='404 Not Found')

        if detected_type.startswith('text/'):
            detected_type += '; charset=utf-8'
        return HTTPResponse(content, content_type=detected_type)