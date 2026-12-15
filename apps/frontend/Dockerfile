FROM nginx:1.27-alpine

# Page statique + configuration nginx minimale
COPY html/ /usr/share/nginx/html/
COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 8080
