FROM nginx:1.27-alpine
# Remove default config and replace with ours
RUN rm /etc/nginx/conf.d/default.conf
COPY nginx.conf /etc/nginx/conf.d/edusphere.conf
EXPOSE 80
