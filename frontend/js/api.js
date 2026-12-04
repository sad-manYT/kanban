// Все запросы к бэкенду проходят через функцию api().
function errorText(data, status) {
  if (data && typeof data.detail === 'string') return data.detail;
  if (status === 422) return 'Некорректные данные запроса';
  return 'Ошибка сервера (код ' + status + ')';
}

async function api(method, path, body) {
  const headers = {};
  const token = localStorage.getItem('token');
  if (token) headers['Authorization'] = 'Bearer ' + token;
  if (body !== undefined) headers['Content-Type'] = 'application/json';

  let resp;
  try {
    resp = await fetch(API_URL + path, {
      method,
      headers,
      body: body !== undefined ? JSON.stringify(body) : undefined,
    });
  } catch (e) {
    throw new Error('Не удаётся связаться с сервером. Проверьте, что бэкенд запущен.');
  }

  // Токен устарел или недействителен: возвращаем на страницу входа
  if (resp.status === 401 && token && path !== '/login') {
    logout();
    throw new Error('Сессия истекла. Войдите снова.');
  }
  if (resp.status === 204) return null;
  const data = await resp.json().catch(() => null);
  if (!resp.ok) throw new Error(errorText(data, resp.status));
  return data;
}
