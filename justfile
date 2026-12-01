db-up:
    docker compose up -d

db-down:
    docker compose down

db-up-fresh:
    docker compose down -v
    docker compose up -d

alias up := db-up
alias down := db-down
alias fresh := db-up-fresh
