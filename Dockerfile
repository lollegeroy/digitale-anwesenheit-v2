FROM composer:2 AS composer
FROM php:8.3-apache-bookworm

RUN apt-get update \
    && apt-get install -y --no-install-recommends libsqlite3-dev libonig-dev libpng-dev libxml2-dev libzip-dev unzip \
    && docker-php-ext-install -j"$(nproc)" gd zip \
    && a2enmod rewrite \
    && a2disconf other-vhosts-access-log \
    && rm -rf /var/lib/apt/lists/*

COPY --from=composer /usr/bin/composer /usr/local/bin/composer
WORKDIR /var/www/html
COPY php/composer.json php/composer.lock ./
RUN composer install --no-dev --no-interaction --prefer-dist --no-progress --optimize-autoloader --no-scripts
COPY php/ ./
COPY docker/apache.conf /etc/apache2/sites-available/000-default.conf
RUN mkdir -p var && chown www-data:www-data var && chmod 0700 var
EXPOSE 80
