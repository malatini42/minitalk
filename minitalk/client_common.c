/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   client_common.c                                    :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: mahautlatinis <mahautlatinis@student.42    +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2021/06/14 19:53:59 by malatini          #+#    #+#             */
/*   Updated: 2023/10/07 20:20:48 by mahautlatin      ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

#include "minitalk.h"

static pid_t	parse_pid(const char *value)
{
	int	pid;
	int	digit;

	pid = 0;
	while (*value >= '0' && *value <= '9')
	{
		digit = *value - '0';
		if (pid > (INT_MAX - digit) / 10)
			return (0);
		pid = pid * 10 + digit;
		value++;
	}
	if (*value != '\0')
		return (0);
	return ((pid_t)pid);
}

static int	send_message(pid_t pid, const char *message)
{
	while (*message)
	{
		if (!send_byte(pid, (unsigned char)*message))
			return (0);
		message++;
	}
	return (send_byte(pid, '\0'));
}

static int	report_usage(int argc)
{
	if (argc == 2)
		write(2, MISSING_STRING_ERROR, sizeof(MISSING_STRING_ERROR) - 1);
	else
		write(2, CLIENT_USAGE, sizeof(CLIENT_USAGE) - 1);
	return (EXIT_FAILURE);
}

int	run_client(int argc, char **argv)
{
	pid_t	pid;

	if (argc != 3)
		return (report_usage(argc));
	pid = parse_pid(argv[1]);
	if (pid <= 0 || pid == getpid())
	{
		write(2, PID_ERROR, sizeof(PID_ERROR) - 1);
		return (EXIT_FAILURE);
	}
	if (!setup_sender(pid) || !send_message(pid, argv[2]))
	{
		write(2, DELIVERY_ERROR, sizeof(DELIVERY_ERROR) - 1);
		return (EXIT_FAILURE);
	}
	return (EXIT_SUCCESS);
}
