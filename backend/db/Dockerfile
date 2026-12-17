FROM postgres:16
COPY db/init/02-readonly-role.sh /docker-entrypoint-initdb.d/02-readonly-role.sh
RUN chmod 0555 /docker-entrypoint-initdb.d/02-readonly-role.sh
