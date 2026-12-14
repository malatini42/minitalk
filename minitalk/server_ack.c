/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   server_ack.c                                       :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: mahautlatinis <mahautlatinis@student.42    +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2021/06/14 19:55:37 by malatini          #+#    #+#             */
/*   Updated: 2023/10/07 20:20:46 by mahautlatin      ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

#include "minitalk.h"

static t_ack	g_response;

void	queue_receiver_ack(pid_t sender, int answer)
{
	if (answer == SIGUSR2 || g_response.signal != 0)
		kill(sender, SIGUSR2);
	else
	{
		g_response.pid = sender;
		g_response.signal = answer;
	}
}

/* Reply after returning from sigaction. Darwin may not retain sender
 * metadata for signals sent while the previous handler masks them.
 */
void	flush_receiver_ack(void)
{
	pid_t	sender;

	if (g_response.signal == 0)
		return ;
	sender = g_response.pid;
	g_response.signal = 0;
	kill(sender, SIGUSR1);
}

static void	receive_bit(int sig, siginfo_t *info, void *context)
{
	int	ack;
	int	saved_errno;

	(void)context;
	saved_errno = errno;
	ack = decode_signal(sig, info->si_pid);
	if (ack != 0)
		queue_receiver_ack(info->si_pid, ack);
	errno = saved_errno;
}

int	setup_receiver(int bonus)
{
	struct sigaction	action;

	set_receiver_bonus(bonus);
	action.sa_sigaction = receive_bit;
	action.sa_flags = SA_SIGINFO;
	sigemptyset(&action.sa_mask);
	sigaddset(&action.sa_mask, SIGUSR1);
	sigaddset(&action.sa_mask, SIGUSR2);
	return (sigaction(SIGUSR1, &action, NULL) == 0
		&& sigaction(SIGUSR2, &action, NULL) == 0);
}
