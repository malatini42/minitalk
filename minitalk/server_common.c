/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   server_common.c                                    :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: mahautlatinis <mahautlatinis@student.42    +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2021/06/14 19:55:37 by malatini          #+#    #+#             */
/*   Updated: 2023/10/07 20:20:46 by mahautlatin      ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

#include "minitalk.h"

static int	print_pid(pid_t pid)
{
	char	buffer[24];
	int		i;

	i = sizeof(buffer);
	buffer[--i] = '\n';
	while (pid > 0)
	{
		buffer[--i] = pid % 10 + '0';
		pid /= 10;
	}
	return (write(1, "My pid is: ", 11) == 11
		&& write(1, buffer + i, sizeof(buffer) - i)
		== (ssize_t)(sizeof(buffer) - i));
}

static int	output_error(void)
{
	write(2, OUTPUT_ERROR, sizeof(OUTPUT_ERROR) - 1);
	return (EXIT_FAILURE);
}

int	run_server(int argc, int bonus)
{
	if (argc != 1)
	{
		write(2, SERVER_USAGE, sizeof(SERVER_USAGE) - 1);
		return (EXIT_FAILURE);
	}
	if (signal(SIGPIPE, SIG_IGN) == SIG_ERR || !setup_receiver(bonus))
		return (EXIT_FAILURE);
	if (!print_pid(getpid()))
		return (output_error());
	while (!get_receiver_finished())
	{
		flush_receiver_ack();
		usleep(1000);
	}
	flush_receiver_ack();
	if (get_receiver_finished() < 0)
		return (output_error());
	return (EXIT_SUCCESS);
}
