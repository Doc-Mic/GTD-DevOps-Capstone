FROM composer:2 AS dependencies
WORKDIR /api
COPY composer.json composer.lock ./
COPY src/ src/
RUN composer install --no-dev --no-interaction --prefer-dist --optimize-autoloader

FROM php:8.3-apache
COPY --from=dependencies /api /opt/research
COPY --chmod=0644 public/index.php /var/www/html/index.php
RUN chmod -R a+rX /opt/research
RUN mkdir -p /var/lib/capstone && chown www-data:www-data /var/lib/capstone \
    && echo 'FallbackResource /index.php' > /etc/apache2/conf-available/routes.conf \
    && a2enconf routes && cp "$PHP_INI_DIR/php.ini-production" "$PHP_INI_DIR/php.ini"
EXPOSE 80
