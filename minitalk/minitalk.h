/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   minitalk.h                                         :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: mahautlatinis <mahautlatinis@student.42    +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2021/06/16 15:46:39 by malatini          #+#    #+#             */
/*   Updated: 2023/10/07 20:18:23 by mahautlatin      ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

#ifndef MINITALK_H
# define MINITALK_H

# include <errno.h>
# include <limits.h>
# include <signal.h>
# include <stdlib.h>
# include <time.h>
# include <unistd.h>

# define MISSING_STRING_ERROR "Error.\nMissing message.\n"
# define PID_ERROR "Error.\nInvalid PID.\n"
# define DELIVERY_ERROR "Error.\nThe message could not be delivered.\n"
# define CLIENT_USAGE "Usage: client <server-pid> <message>\n"
# define SERVER_USAGE "Usage: server\n"
# define OUTPUT_ERROR "Error.\nCannot write server output.\n"
# define TIMEOUT_SECONDS 4
# define BONUS_END "C'est la fin.\n"

typedef struct s_ack
{
	volatile sig_atomic_t	pid;
	volatile sig_atomic_t	signal;
}	t_ack;

typedef struct s_receiver
{
	volatile sig_atomic_t	sender;
	volatile sig_atomic_t	seconds;
	volatile sig_atomic_t	nanos;
	volatile sig_atomic_t	bits;
	volatile sig_atomic_t	byte;
	volatile sig_atomic_t	bonus;
	volatile sig_atomic_t	finished;
}	t_receiver;

void			queue_receiver_ack(pid_t sender, int answer);
void			flush_receiver_ack(void);
int				setup_sender(pid_t pid);
int				send_byte(pid_t pid, unsigned char byte);
int				setup_receiver(int bonus);
int				decode_signal(int sig, pid_t sender);
void			set_receiver_bonus(int bonus);
sig_atomic_t	get_receiver_finished(void);
int				run_server(int argc, int bonus);
int				run_client(int argc, char **argv);

#endif
