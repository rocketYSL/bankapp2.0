from urllib.parse import parse_qs

class HTTPRequest:
    def __init__(self,environ):
        self.environ = environ
        self.method = environ['REQUEST_METHOD']
        self.path = environ['PATH_INFO']
        self.query = parse_qs(environ['QUERY_STRING'])
        self.form = None

    def _readform_(self):
        """Читает и разбирает тело POST-запроса. Поток можно прочитать только один раз."""
        length = int(self.environ.get('CONTENT_LENGTH') or 0)
        raw = self.environ['wsgi.input'].read(length).decode('utf-8')
        return parse_qs(raw)
    def form_value(self,name,default=''):
        """Возвращает значение поля формы по имени. Если поле не найдено, возвращает default."""
        if self.form is None:
            self.form = self._readform_()
        return self.form.get(name,[default])[0]


class HTTPResponse:
      """Ответ: статус, заголовки и тело"""
      def __init__(self, body=b'',status = '200 OK',content_type = 'text/html; charset=utf-8'):
        if isinstance(body,str):
            body = body.encode('utf-8')
        self.body = body
        self.status = status
        self.headers = [('Content-Type',content_type)]

      def add_header(self,name,value):
        """Добавляет заголовок в ответ"""
        self.headers.append((name,value))
      def send(self,start_response):
        """Отправляет ответ клиенту"""
        headers = self.headers + [('Content-Length', str(len(self.body)))]
        start_response(self.status,headers)
        return [self.body]

          
    
