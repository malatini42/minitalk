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

static void	put_pid(pid_t pid)
{
	char	digit;

	if (pid > 9)
		put_pid(pid / 10);
	digit = pid % 10 + '0';
	write(1, &digit, 1);
}

int	run_server(int bonus)
{
	if (!setup_receiver(bonus))
		return (EXIT_FAILURE);
	write(1, "My pid is: ", 11);
	put_pid(getpid());
	write(1, "\n", 1);
	while (!get_receiver_finished())
	{
		flush_receiver_ack();
		usleep(1000);
	}
	flush_receiver_ack();
	return (EXIT_SUCCESS);
}
