/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   server_signals.c                                   :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: mahautlatinis <mahautlatinis@student.42    +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2021/06/14 19:55:37 by malatini          #+#    #+#             */
/*   Updated: 2023/10/07 20:20:46 by mahautlatin      ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

#include "minitalk.h"

static t_receiver	g_receiver;

/* Only the two mutually masked signal handlers update this timestamp. */
static int	can_receive(pid_t sender)
{
	struct timespec	now;
	unsigned int	elapsed;

	if (clock_gettime(CLOCK_MONOTONIC, &now) == -1)
		return (0);
	elapsed = (unsigned int)now.tv_sec - (unsigned int)g_receiver.seconds;
	if (g_receiver.sender != sender)
	{
		if (g_receiver.sender != 0 && (elapsed < TIMEOUT_SECONDS
				|| (elapsed == TIMEOUT_SECONDS
					&& now.tv_nsec < g_receiver.nanos))
			&& (kill(g_receiver.sender, 0) == 0 || errno != ESRCH))
			return (0);
		g_receiver.sender = sender;
		g_receiver.bits = 0;
		g_receiver.byte = 0;
	}
	g_receiver.seconds = now.tv_sec;
	g_receiver.nanos = now.tv_nsec;
	return (1);
}

static int	write_byte(void)
{
	unsigned char	byte;

	byte = (unsigned char)g_receiver.byte;
	g_receiver.bits = 0;
	g_receiver.byte = 0;
	if ((byte || g_receiver.bonus) && write(1, &byte, 1) != 1)
	{
		g_receiver.sender = 0;
		return (0);
	}
	if (byte == 0)
	{
		g_receiver.sender = 0;
		if (g_receiver.bonus)
		{
			g_receiver.finished = 1;
			return (write(1, BONUS_END, sizeof(BONUS_END) - 1)
				== sizeof(BONUS_END) - 1);
		}
	}
	return (1);
}

int	decode_signal(int sig, pid_t sender)
{
	if (sender <= 0)
		return (0);
	if (g_receiver.finished || !can_receive(sender))
		return (SIGUSR2);
	g_receiver.byte = (unsigned int)g_receiver.byte << 1;
	if (sig == SIGUSR2)
		g_receiver.byte += 1;
	g_receiver.bits++;
	if (g_receiver.bits == 8 && !write_byte())
	{
		g_receiver.finished = -1;
		return (SIGUSR2);
	}
	return (SIGUSR1);
}

void	set_receiver_bonus(int bonus)
{
	g_receiver.bonus = bonus;
}

sig_atomic_t	get_receiver_finished(void)
{
	return (g_receiver.finished);
}
