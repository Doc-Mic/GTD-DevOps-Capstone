<?php
declare(strict_types=1);

use Capstone\Analysis;

require is_file('/opt/research/vendor/autoload.php')
    ? '/opt/research/vendor/autoload.php'
    : dirname(__DIR__) . '/vendor/autoload.php';

function respond(array $data, int $status = 200): never
{
    http_response_code($status);
    echo json_encode($data, JSON_THROW_ON_ERROR);
    exit;
}

function research(string $endpoint, array $params = []): array
{
    $base = getenv('RESEARCH_URL') ?: 'http://ml-service:5000';
    $url = $base . '/api/' . $endpoint . '?' . http_build_query($params);
    $context = stream_context_create(['http' => [
        'timeout' => 8, 'ignore_errors' => true, 'follow_location' => 0
    ]]);
    $body = @file_get_contents($url, false, $context);
    if ($body === false) {
        respond(['error'=>'Research service unavailable.'], 503);
    }
    $payload = json_decode($body, true, 512, JSON_THROW_ON_ERROR);
    if (!is_array($payload)) {
        respond(['error'=>'Invalid research response.'], 502);
    }
    if (isset($payload['error'])) {
        respond($payload, str_contains($http_response_header[0] ?? '', ' 400 ') ? 400 : 503);
    }
    return $payload;
}

header('Content-Type: application/json; charset=utf-8');
header('Cache-Control: no-store');
header('X-Content-Type-Options: nosniff');
$method = $_SERVER['REQUEST_METHOD'];
$path = parse_url($_SERVER['REQUEST_URI'], PHP_URL_PATH);
$origin = $_SERVER['HTTP_ORIGIN'] ?? '';
if ($origin !== '') {
    $allowed = explode(',', getenv('APP_ORIGINS') ?: 'http://localhost:8080,http://127.0.0.1:8080');
    if (!in_array($origin, $allowed, true)) {
        respond(['error'=>'Origin not allowed.'], 403);
    }
    header('Vary: Origin');
    header('Access-Control-Allow-Origin: ' . $origin);
    header('Access-Control-Allow-Credentials: true');
    header('Access-Control-Allow-Methods: GET, POST, OPTIONS');
    header('Access-Control-Allow-Headers: Content-Type');
}
if ($method === 'OPTIONS') {
    http_response_code(204);
    exit;
}

try {
    if ($method === 'GET' && $path === '/api/health') {
        respond(['service'=>'php', 'status'=>'ok']);
    }
    if ($method === 'GET' && $path === '/api/metadata') {
        respond(research('metadata') + ['datasetLabel'=>getenv('DATASET_LABEL') ?: 'Synthetic demonstration']);
    }
    if ($method === 'GET' && $path === '/api/dashboard') {
        $dashboard = research('dashboard', $_GET === [] ? [] : Analysis::filters($_GET));
        respond($dashboard + ['comparison'=>Analysis::compare($dashboard)]);
    }

    $input = [];
    if ($method === 'POST') {
        if (strtolower(trim(explode(';', $_SERVER['CONTENT_TYPE'] ?? '')[0])) !== 'application/json') {
            respond(['error'=>'JSON requests only.'], 415);
        }
        $raw = file_get_contents('php://input', false, null, 0, 8193);
        if (!$raw || strlen($raw) > 8192 || !is_array($input = json_decode($raw, true))) {
            respond(['error'=>'Invalid JSON body.'], 400);
        }
    }
    if ($method === 'POST' && $path === '/api/evaluate') {
        respond(research('evaluate', Analysis::filters($input)));
    }
    session_name('gtd_session');
    session_start(['use_strict_mode'=>true,'cookie_httponly'=>true,'cookie_samesite'=>'Lax',
        'cookie_secure'=>getenv('SECURE_COOKIES') === 'true']);
    $uid = $_SESSION['uid'] ?? null;
    if ($method === 'GET' && $path === '/api/session') {
        respond(['email'=>$_SESSION['email'] ?? null]);
    }
    if ($method === 'POST' && $path === '/api/logout') {
        $_SESSION = [];
        session_destroy();
        respond(['ok'=>true]);
    }
    $db = new PDO('sqlite:' . (getenv('DB_FILE') ?: '/var/lib/capstone/app.sqlite'));
    $db->exec('PRAGMA busy_timeout = 3000');
    $db->exec('PRAGMA foreign_keys = ON');
    $db->exec('CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY, email TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL)');
    $db->exec('CREATE TABLE IF NOT EXISTS results (
        id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id),
        created TEXT DEFAULT CURRENT_TIMESTAMP, payload TEXT NOT NULL)');
    if ($method === 'POST' && in_array($path, ['/api/register','/api/login'], true)) {
        $email = is_string($input['email'] ?? null) ? strtolower(trim($input['email'])) : '';
        $password = $input['password'] ?? '';
        if (!filter_var($email, FILTER_VALIDATE_EMAIL) || !is_string($password)
            || strlen($password) < 10 || strlen($password) > 72 || str_contains($password, "\0")) {
            respond(['error'=>'Enter a valid email and a password of 10 to 72 bytes.'], 422);
        }
        if ($path === '/api/register') {
            $stmt = $db->prepare('INSERT OR IGNORE INTO users(email,password_hash) VALUES (?,?)');
            $stmt->execute([$email,password_hash($password, PASSWORD_DEFAULT)]);
            if (!$stmt->rowCount()) {
                respond(['error'=>'This email is already registered.'], 409);
            }
        }
        $stmt = $db->prepare('SELECT * FROM users WHERE email=?');
        $stmt->execute([$email]);
        $user = $stmt->fetch(PDO::FETCH_ASSOC);
        if (!$user || !password_verify($password, $user['password_hash'])) {
            respond(['error'=>'Invalid sign-in details.'], 401);
        }
        session_regenerate_id(true);
        $_SESSION = ['uid'=>$user['id'], 'email'=>$email];
        respond(['email'=>$email], $path === '/api/register' ? 201 : 200);
    }
    if (!$uid) {
        respond(['error'=>'Sign in to manage saved analyses.'], 401);
    }
    if ($path === '/api/results' && $method === 'POST') {
        $dashboard = research('dashboard', Analysis::filters($input));
        if (!$dashboard['totals']['incidents']) {
            respond(['error'=>'This selection contains no records.'], 422);
        }
        $result = Analysis::compare($dashboard) + [
            'datasetLabel'=>getenv('DATASET_LABEL') ?: 'Synthetic demonstration',
            'model'=>research('evaluate', Analysis::filters($input)),
        ];
        $db->prepare('INSERT INTO results(user_id,payload) VALUES (?,?)')
           ->execute([$uid,json_encode($result, JSON_THROW_ON_ERROR)]);
        respond(['id'=>(int)$db->lastInsertId(), 'result'=>$result], 201);
    }
    if ($path === '/api/results' && $method === 'GET') {
        $stmt = $db->prepare('SELECT id,created,payload FROM results WHERE user_id=? ORDER BY id DESC LIMIT 50');
        $stmt->execute([$uid]);
        $items = [];
        foreach ($stmt as $row) {
            $data = json_decode($row['payload'], true);
            $items[] = ['id'=>$row['id'],'created'=>$row['created'],'filters'=>$data['filters'],'datasetLabel'=>$data['datasetLabel']];
        }
        respond(['items'=>$items]);
    }
    if ($method === 'GET' && is_string($path) && preg_match('#^/api/results/([0-9]+)$#D', $path, $match)) {
        $stmt = $db->prepare('SELECT payload FROM results WHERE id=? AND user_id=?');
        $stmt->execute([$match[1],$uid]);
        $row = $stmt->fetchColumn();
        if ($row !== false) {
            respond(['id'=>(int)$match[1], 'result'=>json_decode($row, true)]);
        }
    }
    respond(['error'=>'Not found.'], 404);
} catch (InvalidArgumentException $e) {
    respond(['error'=>$e->getMessage()], 400);
} catch (Throwable $e) {
    error_log('Request failed: ' . get_class($e));
    respond(['error'=>'Unable to complete request.'], 500);
}
