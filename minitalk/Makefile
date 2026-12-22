CLIENT = client
SERVER = server
CLIENT_B = bonus/client_bonus
SERVER_B = bonus/server_bonus

CC ?= cc
CFLAGS ?= -Wall -Wextra -Werror
PYTHON ?= python3
RM ?= rm -f

SRCS_CLIENT_COMMON = client_common.c client_signals.c
SRCS_CLIENT = client.c $(SRCS_CLIENT_COMMON)
SRCS_CLIENT_B = bonus/client_bonus.c $(SRCS_CLIENT_COMMON)
SRCS_SERVER_COMMON = server_common.c server_signals.c server_ack.c
SRCS_SERVER = server.c $(SRCS_SERVER_COMMON)
SRCS_SERVER_B = bonus/server_bonus.c $(SRCS_SERVER_COMMON)

OBJS_CLIENT = $(SRCS_CLIENT:.c=.o)
OBJS_CLIENT_B = $(SRCS_CLIENT_B:.c=.o)
OBJS_SERVER = $(SRCS_SERVER:.c=.o)
OBJS_SERVER_B = $(SRCS_SERVER_B:.c=.o)

all: $(CLIENT) $(SERVER)

bonus: $(CLIENT_B) $(SERVER_B)

$(CLIENT): $(OBJS_CLIENT)
	$(CC) $(CFLAGS) -o $@ $^

$(SERVER): $(OBJS_SERVER)
	$(CC) $(CFLAGS) -o $@ $^

$(CLIENT_B): $(OBJS_CLIENT_B)
	$(CC) $(CFLAGS) -o $@ $^

$(SERVER_B): $(OBJS_SERVER_B)
	$(CC) $(CFLAGS) -o $@ $^

%.o: %.c minitalk.h
	$(CC) $(CPPFLAGS) $(CFLAGS) -c $< -o $@

clean:
	$(RM) $(sort $(OBJS_CLIENT) $(OBJS_CLIENT_B) $(OBJS_SERVER) $(OBJS_SERVER_B))

fclean: clean
	$(RM) $(CLIENT) $(SERVER) $(CLIENT_B) $(SERVER_B) ../tests/decoder

../tests/decoder: ../tests/decoder.c server_signals.o minitalk.h
	$(CC) $(CPPFLAGS) $(CFLAGS) -I. $< server_signals.o -o $@

test: all bonus ../tests/decoder
	$(PYTHON) ../tests/test_delivery.py

re: fclean all

.PHONY: all bonus clean fclean test re
