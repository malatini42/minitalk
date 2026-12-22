/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   client_signals.c                                   :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: mahautlatinis <mahautlatinis@student.42    +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2021/06/14 19:53:59 by malatini          #+#    #+#             */
/*   Updated: 2023/10/07 20:20:48 by mahautlatin      ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

#include "minitalk.h"

static t_ack	g_ack;

static void	receive_ack(int sig, siginfo_t *info, void *context)
{
	(void)context;
	if (info->si_pid == g_ack.pid)
		g_ack.signal = sig;
}

int	setup_sender(pid_t pid)
{
	struct sigaction	action;

	g_ack.pid = pid;
	action.sa_sigaction = receive_ack;
	action.sa_flags = SA_SIGINFO;
	sigemptyset(&action.sa_mask);
	sigaddset(&action.sa_mask, SIGUSR1);
	sigaddset(&action.sa_mask, SIGUSR2);
	return (sigaction(SIGUSR1, &action, NULL) == 0
		&& sigaction(SIGUSR2, &action, NULL) == 0);
}

static int	wait_for_ack(void)
{
	struct timespec	start;
	struct timespec	now;

	if (clock_gettime(CLOCK_MONOTONIC, &start) == -1)
		return (0);
	while (g_ack.signal == 0)
	{
		if (clock_gettime(CLOCK_MONOTONIC, &now) == -1
			|| now.tv_sec - start.tv_sec > TIMEOUT_SECONDS
			|| (now.tv_sec - start.tv_sec == TIMEOUT_SECONDS
				&& now.tv_nsec >= start.tv_nsec))
			break ;
		usleep(1000);
	}
	return (g_ack.signal);
}

int	send_byte(pid_t pid, unsigned char byte)
{
	int	bit;
	int	sig;

	bit = 7;
	while (bit >= 0)
	{
		g_ack.signal = 0;
		sig = SIGUSR1;
		if ((byte >> bit) & 1U)
			sig = SIGUSR2;
		if (kill(pid, sig) == -1 || wait_for_ack() != SIGUSR1)
			return (0);
		bit--;
	}
	return (1);
}
